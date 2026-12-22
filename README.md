# BTL MIS — MIS Store (bán hàng thời trang)

Hướng dẫn từ A→Z dành cho **người không rành kỹ thuật**: làm lại toàn bộ bài tập lớn môn MIS từ một thư mục trống đến khi có đủ sản phẩm để nộp.

**Bài toán:** một cửa hàng thời trang nhỏ cần lưu đơn hàng và xem được doanh thu / tồn kho trực quan. Dự án gồm 4 mảnh ghép:

| Mảnh | Là gì | Nằm ở đâu |
|---|---|---|
| 1. Cơ sở dữ liệu | 7 bảng lưu danh mục, sản phẩm, khách, nhân viên, đơn hàng, dòng hàng, nhật ký kho — đặt trên **Supabase** (Postgres trên mây, miễn phí) | [`database/supabase_schema_and_seed.sql`](database/supabase_schema_and_seed.sql) |
| 2. Ứng dụng web nhập liệu | 1 file HTML mở bằng trình duyệt, nhập khách / sản phẩm / đơn hàng → ghi thẳng vào Supabase | [`index.html`](index.html) |
| 3. Báo cáo Power BI | 3 trang biểu đồ + 1 trang chi tiết khách (drill-through), 39 công thức tính toán (DAX) | [`powerbi/`](powerbi/) |
| 4. Sơ đồ & tài liệu | Sơ đồ quan hệ bảng (ERD) + hướng dẫn + kế hoạch + yêu cầu đề bài | [`database/erd_diagram.png`](database/erd_diagram.png), [`docs/`](docs/) |

> **Bạn muốn biết chi tiết từng bước kỹ thuật hơn?** Xem [`docs/HUONG_DAN_THUC_HANH.md`](docs/HUONG_DAN_THUC_HANH.md). File bạn đang đọc là "bản dễ hiểu nhất" — chỉ cần làm theo thứ tự dưới đây, **không cần cài lập trình gì cả**.

---

## Mục lục

1. [Bạn cần chuẩn bị gì](#1-bạn-cần-chuẩn-bị-gì)
2. [Bản đồ thư mục — mỗi file là gì](#2-bản-đồ-thư-mục--mỗi-file-là-gì)
3. [Bước 1: Tạo "kho dữ liệu" trên Supabase](#3-bước-1-tạo-kho-dữ-liệu-trên-supabase)
4. [Bước 2: Chạy file SQL để tạo 7 bảng và dữ liệu mẫu](#4-bước-2-chạy-file-sql-để-tạo-7-bảng-và-dữ-liệu-mẫu)
5. [Bước 3: Mở ứng dụng web nhập liệu và thử nhập đơn](#5-bước-3-mở-ứng-dụng-web-nhập-liệu-và-thử-nhập-đơn)
6. [Bước 4: Mở Power BI, nối với Supabase và lưu file .pbix](#6-bước-4-mở-power-bi-nối-với-supabase-và-lưu-file-pbix)
7. [Bước 5: Xem báo cáo và kịch bản demo thuyết trình](#7-bước-5-xem-báo-cáo-và-kịch-bản-demo-thuyết-trình)
8. [Bước 6: Đối chiếu số liệu và làm báo cáo Word](#8-bước-6-đối-chiếu-số-liệu-và-làm-báo-cáo-word)
9. [Bước 7: Nộp bài và thuyết trình](#9-bước-7-nộp-bài-và-thuyết-trình)
10. [Câu hỏi thường gặp (FAQ)](#10-câu-hỏi-thường-gặp-faq)
11. [Dành cho người muốn sửa mã nguồn](#11-dành-cho-người-muốn-sửa-mã-nguồn)

---

## 1. Bạn cần chuẩn bị gì

### Bắt buộc để làm xong bài

| Cần | Vì sao | Ghi chú |
|---|---|---|
| **Trình duyệt web** (Chrome, Edge hoặc Firefox) | Mở web app + trang quản trị Supabase | Trình duyệt nào cũng được, không cần cài thêm |
| **Tài khoản Supabase** (miễn phí) | Nơi chứa CSDL và cung cấp phần đăng nhập cho web app | Đăng ký tại <https://supabase.com> — dùng email trường hoặc Gmail đều được |
| **Power BI Desktop** (miễn phí, bản Windows) | Mở file báo cáo, chạy thử, lưu `.pbix`, chụp ảnh cho báo cáo Word | Tải ở Microsoft Store hoặc trang tải của Microsoft. Phiên bản ≥ 2.110 |
| **Microsoft Word** (hoặc Google Docs xuất .docx) | Viết báo cáo Word | Dùng Word trên web cũng được |

### Chỉ cần khi muốn tự sửa giao diện web (không bắt buộc)

| Cần | Vì sao |
|---|---|
| **Node.js 22 + pnpm** | Sửa mã nguồn trong `webapp/` rồi build lại ra `index.html` |
| **Python 3 + Docker** (hoặc Postgres) | Chạy lại các bộ sinh ảnh evidence / kiểm tra Power BI (mục 11) |

> Không có máy Windows để cài Power BI Desktop? Bạn vẫn hoàn thành được phần lớn: tạo Supabase, chạy SQL, dùng web app, xem ảnh mẫu trong `powerbi/evidence/`. Bước lưu `.pbix` và chụp ảnh từ Power BI cần một máy Windows cài Power BI Desktop. Mượn máy phòng máy tính của trường là được.

### Không cần làm gì để demo

- Không cần cài Node, không cần chạy server, không cần Internet ngoài việc trình duyệt gọi tới Supabase.
- File `index.html` ở thư mục gốc đã "đóng gói sẵn" toàn bộ ứng dụng — mở là chạy.

---

## 2. Bản đồ thư mục — mỗi file là gì

```
btl/                         ← thư mục gốc dự án
│
├── README.md                ← bạn đang đọc — hướng dẫn dễ hiểu (bắt đầu từ đây)
├── index.html               ← ỨNG DỤNG WEB hoàn chỉnh 1 file — mở bằng trình duyệt là dùng
├── CLAUDE.md                ← ghi chú nội bộ cho trợ lý AI làm việc với mã nguồn (có thể bỏ qua)
│
├── database/                ← MẢNH 1: dữ liệu
│   ├── supabase_schema_and_seed.sql  ← chạy 1 lần vào Supabase để tạo 7 bảng + dữ liệu mẫu
│   ├── erd_diagram.png               ← ảnh sơ đồ quan hệ 7 bảng (chèn vào báo cáo Word)
│   ├── erd_diagram.svg               ← cùng sơ đồ, dạng vector (phóng to không vỡ)
│   └── erd_diagram.mmd               ← mã nguồn sơ đồ (chỉ sửa khi muốn vẽ lại sơ đồ)
│
├── powerbi/                 ← MẢNH 3: báo cáo phân tích
│   ├── Bao_Cao.pbip          ← file mở bằng Power BI Desktop (như "file .pbix")
│   ├── Bao_Cao.Report/       ← trang báo cáo (tự sinh, không sửa tay)
│   ├── Bao_Cao.SemanticModel/ ← mô hình dữ liệu + 39 công thức (tự sinh, không sửa tay)
│   ├── DAX_Library.md        ← bảng tra 39 công thức DAX (đọc để hiểu / chép vào báo cáo)
│   ├── README.md             ← hướng dẫn kỹ thuật cho Power BI (nối Supabase, Q&A, kiểm số liệu)
│   ├── evidence/             ← ẢNH MẪU để chèn báo cáo Word + data.json (số liệu kiểm đối)
│   │   ├── Page1_TongQuan.png / Page2_SanPham_TonKho.png / Page3_KhachHang.png
│   │   ├── Model_StarSchema.png     ← ảnh mô hình quan hệ trên Power BI
│   │   ├── DAX_KiemDoi.png          ← bảng đối chiếu công thức ↔ SQL
│   │   └── data.json                ← số liệu gốc (để đối chiếu)
│   └── tools/                ← các script Python tự sinh lại mô hình/báo cáo/ảnh (không cần chạy thường)
│
├── docs/                    ← TÀI LIỆU & YÊU CẦU
│   ├── HUONG_DAN_THUC_HANH.md          ← hướng dẫn thực hành chi tiết (bản kỹ thuật)
│   ├── ke-hoach-trien-khai-chi-tiet.md ← kế hoạch triển khai chi tiết từng phase
│   ├── ke-hoach-trien-khai.md          ← kế hoạch rút gọn
│   └── yeu-cau-bai-tap-lon-cuoi-ky-nhom.md ← đề bài + thang điểm thầy cô đưa
│
├── webapp/                  ← MÃ NGUỒN của ứng dụng web (chỉ người sửa code cần)
│   ├── src/ (App.tsx, lib/supabase.ts, components/…)
│   ├── scripts/inline.mjs    ← gom code thành 1 file index.html
│   ├── package.json           ← danh sách thư viện
│   └── README.md
│
└── nop-bai/                 ← THƯ MỤC NỘP BÀI - để gom báo cáo, slide, .pbix, ảnh chụp cuối kỳ
```

**Quy tắc vàng cho người mới:** chỉ cần mở **`index.html`** (web app) và **`powerbi/Bao_Cao.pbip`** (Power BI). Các file khác dùng khi hướng dẫn chỉ tới.

---

## 3. Bước 1: Tạo "kho dữ liệu" trên Supabase

> Mục tiêu: có một CSDL trống trên mây + lấy 2 thông tin để đăng nhập (Project URL và anon key).

### 3.1. Đăng ký và tạo project

1. Mở trình duyệt → vào <https://supabase.com> → **Start your project** (hoặc **Sign in**) → đăng ký bằng GitHub/Email.
2. Trong Dashboard bấm **New project**.
   - **Project name**: gõ `mis-store` (tên gì cũng được).
   - **Database Password**: đặt 1 mật khẩu đủ mạnh → **ghi lại cẩn thận vào nơi an toàn** (Power BI sẽ cần mật khẩu này ở Bước 4; quên thì có thể đặt lại, nhưng mất thời gian).
   - **Region**: chọn khu vực gần Việt Nam nhất, ví dụ *Southeast Asia (Singapore)*.
3. Bấm **Create new project** → đợi khoảng 1–2 phút đến khi project báo sẵn sàng (chấm xanh).

### 3.2. Lấy 2 thông tin cho web app

Ở trang Dashboard của project vừa tạo:

1. Bấm nút **Connect** (thanh trên cùng). Hộp thoại hiện ra:
   - Dòng **Project URL** có dạng `https://abcdefgh.supabase.co` → **copy** (đây là "địa chỉ nhà" của CSDL).
   - Mục **API keys** (hoặc vào **Settings → API Keys**): lấy khóa công khai:
     - Nếu thấy khóa có dạng `sb_publishable_...` → copy khóa này (**publishable key**).
     - Nếu chỉ thấy khóa dài bắt đầu `eyJ...` → copy khóa tên **anon public**.
   - Cả hai loại khóa trên đều dùng được cho web app (web app gọi chung là "Anon key").

> ⚠️ **Không bao giờ** copy khóa có chữ `secret` / `service_role` / `sb_secret_...` vào web app hay dán vào dự án. Đó là "chìa khóa vạn năng", ai có nó cũng đọc/ghi được toàn bộ dữ liệu.

### 3.3. Ghi nhớ thêm 1 thông tin cho Power BI (Bước 4)

Trong cùng hộp thoại **Connect** → chọn **Session pooler** → thấy một chuỗi dạng:

```
postgresql://postgres.abcdefgh:[MẬT-KHẨU-DB]@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres
```

Chép riêng **địa chỉ máy chủ** ở giữa `@` và `:5432` (ví dụ `aws-0-ap-southeast-1.pooler.supabase.com:5432`) và **username** `postgres.abcdefgh` (có gắn mã project). Không tự bịa phần này — luôn chép đúng từ hộp thoại, vì cụm máy chủ (phần `aws-0-...`) có thể khác với tên region.

---

## 4. Bước 2: Chạy file SQL để tạo 7 bảng và dữ liệu mẫu

> Mục tiêu: biến CSDL trống thành 7 bảng có sẵn dữ liệu mẫu (5 danh mục, 15 sản phẩm, 8 khách, 4 nhân viên, 24 đơn hàng…) và các "nút bấm thông minh" (RPC) để ghi đơn an toàn.

### 4.1. Chạy file

1. Vào Dashboard Supabase → menu bên trái chọn **SQL Editor** (biểu tượng `</>`).
2. Bấm **New query** để mở ô soạn SQL.
3. Trên máy bạn, mở file [`database/supabase_schema_and_seed.sql`](database/supabase_schema_and_seed.sql) bằng Notepad / VS Code / TextEdit → **Ctrl+A → Ctrl+C** (chọn tất cả, copy toàn bộ).
4. Dán vào ô SQL Editor → bấm **Run** (hoặc Ctrl/⌘ + Enter) → chờ vài giây đến khi hiện **"Success. No rows returned"**.

> File này rất "lì": chạy lại lần 2, lần 3 … thoải mái vẫn không lỗi trùng, và luôn đưa dữ liệu về trạng thái gốc. Cứ nhớ: **muốn "reset" dữ liệu về ban đầu → chạy lại file này**.

### 4.2. Kiểm tra xem 7 bảng đã có chưa

Menu bên trái → **Table Editor**. Bạn sẽ thấy đúng **7 bảng**: `categories`, `customers`, `employees`, `inventory_logs`, `order_items`, `orders`, `products` (và 1 view `v_order_summary`). Bấm thử bảng `products` → phải thấy **15 dòng sản phẩm**; bảng `orders` → **24 dòng**.

### 4.3. (Tuỳ chọn) Chạy câu kiểm tra số liệu

Trong SQL Editor, tạo query mới, dán đoạn sau rồi Run:

```sql
select 'categories' t, count(*) from public.categories
union all select 'products',       count(*) from public.products        -- 15
union all select 'customers',      count(*) from public.customers       -- 8
union all select 'employees',      count(*) from public.employees       -- 4
union all select 'orders',         count(*) from public.orders          -- 24
union all select 'order_items',    count(*) from public.order_items     -- 47
union all select 'inventory_logs', count(*) from public.inventory_logs  -- 60
order by 1;

-- Doanh thu của các đơn "completed" — số này phải khớp với Power BI:
select sum(oi.quantity * oi.unit_price) as total_revenue
from public.order_items oi join public.orders o using (order_id)
where o.status = 'completed';                                           -- 19210000
```

Nếu kết quả đúng như ghi chú bên phải → bạn đã có một CSDL hoàn chỉnh. Ghi lại con số **19.210.000** (doanh thu) — dùng để đối chiếu ở Bước 6.

### 4.4. (Tuỳ chọn) Thử ghi một đơn bằng SQL

Bạn có thể bỏ qua bước này và để dành thử ở web app. Nếu vẫn muốn thử trong SQL Editor:

```sql
-- Tạo thử 1 đơn: khách số 1, nhân viên số 1, sản phẩm số 1 × 1, sản phẩm số 12 × 2
select public.create_order(1, 1, '[{"product_id": 1, "quantity": 1}, {"product_id": 12, "quantity": 2}]'::jsonb);
```

Sau khi chạy, bảng `products` có 2 sản phẩm giảm tồn kho đúng và bảng `inventory_logs` có thêm 2 dòng `sale`. **Xong thì chạy lại file SQL gốc** (mục 4.1) để "trả lại" dữ liệu mẫu sạch trước khi làm bước sau.

---

## 5. Bước 3: Mở ứng dụng web nhập liệu và thử nhập đơn

> Mục tiêu: dùng phần mềm nhập liệu thật — ghi khách, sản phẩm, đơn hàng vào Supabase mà không cần gõ SQL.

### 5.1. Mở ứng dụng

1. Trên máy, mở thư mục dự án → **double-click file `index.html`** ở thư mục gốc.
   - Nếu trình duyệt mặc định không phải Chrome: bấm chuột phải → **Open with** → chọn Chrome/Edge.
2. Màn hình đầu tiên là **"Kết nối tới Supabase"**:
   - **Project URL**: dán URL đã lấy ở Bước 1 (`https://abcdefgh.supabase.co`).
   - **Anon key**: dán khóa publishable/anon đã lấy ở Bước 1.
   - Bấm **Kết nối & kiểm tra**.
3. Khi thành công: góc trên phải hiện nhãn xanh **"Đã kết nối"**, thanh trên hiện 4 ô tóm tắt, bên dưới có 4 tab.

> App nhớ cấu hình trong trình duyệt của bạn. Lần sau mở `index.html`, nó tự kết nối — không phải dán lại. Muốn xóa → bấm **Ngắt kết nối**.

### 5.2. Làm quen 4 tab

| Tab | Dùng để làm gì | Ghi chú dễ hiểu |
|---|---|---|
| **Tạo đơn hàng** | Chọn khách → chọn nhân viên → chọn sản phẩm và số lượng → **Lưu đơn hàng** | App tự tính tiền, tự trừ tồn kho, chặn nếu số lượng vượt tồn |
| **Khách hàng** | Thêm khách mới | Họ tên, SĐT 10 số bắt đầu bằng 0, email (nếu có), thành phố |
| **Sản phẩm** | Thêm sản phẩm mới | SKU, danh mục, tên, đơn giá, tồn kho ban đầu, ngưỡng cảnh báo tồn thấp |
| **Đơn gần đây** | Xem lại các đơn vừa nhập | Nguồn: view `v_order_summary`, gọn theo từng đơn |

### 5.3. Thử nhập 1 đơn hàng (kịch bản demo 1 phút)

1. Vào tab **Tạo đơn hàng**.
2. **Khách hàng**: chọn "Nguyễn Văn An — 0901110001". **Nhân viên**: chọn "NV001 — Nguyễn Thị Mai".
3. Dòng sản phẩm #1: chọn **GD001 — Giày sneaker trắng** (danh sách có ghi sẵn *giá · tồn 8*). Số lượng nhập `1`. Bên phải thấy *Thành tiền 850.000 ₫*.
4. Bấm **+ Thêm dòng** → chọn tiếp **PK003 — Thắt lưng da**, số lượng `2` → tổng tiền tạm tính tự cộng lên **1.410.000 ₫**.
5. Bấm **Lưu đơn hàng**. Thấy thông báo xanh "Đã tạo đơn HD-…"; một dòng xanh hiện chữ "Đơn … đã được ghi vào Supabase".

### 5.4. Kiểm chứng kết quả (rất quan trọng để chứng minh "ghi DB thật")

Mở Dashboard Supabase → **Table Editor**:

- Bảng `orders`: xuất hiện đơn mới nhất (mã HD-… , trạng thái `completed`).
- Bảng `order_items`: có 2 dòng của đơn vừa tạo.
- Bảng `products`: GD001 từ **8 → 7**; PK003 từ **97 → 95**.
- Bảng `inventory_logs`: có thêm 2 dòng `sale` (số âm).

Sau khi kiểm chứng xong, **chạy lại file SQL** (mục 4.1) để dọn về dữ liệu mẫu gốc (doanh thu trở lại 19.210.000 ₫).

### 5.5. Thử các trường hợp "nhập sai" (để chứng minh hệ thống chặn)

| Thử | Bạn sẽ thấy |
|---|---|
| Vào tab **Tạo đơn hàng** → chọn **GD002 — Giày chạy bộ** (tồn 5) → nhập số lượng `10` → Lưu | Lỗi đỏ ngay dưới dòng: *"…Giày chạy bộ" chỉ còn 5 sản phẩm trong kho.* — đơn không được gửi |
| Vào tab **Khách hàng** → nhập số điện thoại đã có (`0901110001`) → Thêm | Thông báo lỗi: *Số điện thoại này đã tồn tại trong hệ thống.* |
| Vào tab **Sản phẩm** → nhập SKU đã có (`AT001`) → Thêm | Thông báo lỗi: *Mã SKU đã tồn tại. Vui lòng chọn mã khác.* |
| Nhập email sai dạng `abc` ở tab Khách hàng | Lỗi: *Email không đúng định dạng.* |

> App kiểm tra ở trình duyệt **và** CSDL cũng tự kiểm tra lại. Nghĩa là dù ai đó "lách" giao diện để gửi đi, CSDL vẫn chặn.

### 5.6. Khi bạn muốn "làm sạch" giữa lúc demo

Chạy lại `database/supabase_schema_and_seed.sql` trong SQL Editor (mục 4.1). Mọi đơn thử sẽ biến mất, số liệu trở về chuẩn (24 đơn, doanh thu 19.210.000 ₫).

---

## 6. Bước 4: Mở Power BI, nối với Supabase và lưu file .pbix

> Mục tiêu: mở file báo cáo dự án, đổi địa chỉ máy chủ sang project Supabase của **bạn**, Refresh để lấy dữ liệu thật, rồi lưu ra file `.pbix` để nộp.

### 6.1. Bật tính năng cần thiết trong Power BI Desktop

1. Mở **Power BI Desktop** (trên Windows).
2. Menu **File → Options and settings → Options** → mục **Preview features** → tick **Power BI Project (.pbip) save option** → OK.
3. Khởi động lại Power BI Desktop.

### 6.2. Mở file báo cáo

1. **File → Open** → chọn `powerbi/Bao_Cao.pbip` trong thư mục dự án.
2. Nếu thấy cảnh báo bảo mật về kết nối dữ liệu → chọn tin cậy (**Trust**) cho file.
3. Bạn sẽ thấy báo cáo 3 trang tổng quan / sản phẩm / khách hàng. Lúc này dữ liệu vẫn là của dự án mẫu.

### 6.3. Trỏ Power BI sang CSDL Supabase của bạn

1. Menu **Home → Transform data → Edit parameters** (có thể nằm trong *Transform data → Manage parameters*).
2. Sửa tham số **Server** thành địa chỉ lấy ở Bước 1.3: ví dụ `aws-0-ap-southeast-1.pooler.supabase.com:5432` (đúng địa chỉ trong hộp thoại **Connect → Session pooler** của bạn).
3. Tham số **Database** giữ nguyên `postgres`. Bấm **OK**.
4. Bấm **Home → Refresh**. Lần đầu Power BI sẽ hỏi đăng nhập:
   - **Authentication**: chọn *Database* (tên đăng nhập + mật khẩu).
   - **User name**: `postgres.<mã-project>` (ví dụ `postgres.abcdefgh`) — có gắn mã project, **không** chỉ gõ `postgres`.
   - **Password**: mật khẩu Database Password đã đặt ở Bước 1.
   - Bấm **Connect**. Nếu hiện hộp thoại cảnh báo "connection isn't encrypted" → bấm **OK** để tiếp tục.
5. Chờ Refresh xong (vòng tròn xoay ở góc). Số liệu trên các trang sẽ cập nhật theo dữ liệu Supabase của bạn.

> Nếu Refresh báo lỗi timeout: gần như chắc chắn phần **Server** đang dùng địa chỉ `db.xxxx.supabase.co:5432` (chỉ chạy IPv6). Hãy đổi sang **pooler** `aws-0-...pooler.supabase.com:5432` như bước 2. Bảng lỗi chi tiết nằm ở `docs/HUONG_DAN_THUC_HANH.md` mục 11.

### 6.4. Lưu ra file `.pbix` để nộp

**File → Save As** → chọn thư mục `nop-bai/` → đặt tên `Bao_Cao.pbix` → **Save**.

### 6.5. Xem thử các trang báo cáo đã có gì

| Trang (tab dưới đáy) | Cho biết điều gì | Ví dụ câu hỏi nó trả lời |
|---|---|---|
| **Tổng quan điều hành** | Sức khỏe kinh doanh: doanh thu, số đơn, giá trị trung bình mỗi đơn, khách hàng; doanh thu theo tháng, theo danh mục, theo thành phố, theo nhân viên; Top 5 sản phẩm | "Doanh thu tháng này so với tháng trước tăng hay giảm?" |
| **Sản phẩm & Tồn kho** | Top 10 sản phẩm bán chạy; **cảnh báo tồn kho thấp**; bảng tồn kho hiện tại | "Sản phẩm nào sắp hết hàng cần nhập?" |
| **Khách hàng & Nhân viên** | Khách mới vs khách quay lại theo tháng; khách hàng VIP; hiệu suất từng nhân viên | "Khách nào mua nhiều nhất?" |
| **Chi tiết khách hàng** *(ẩn — vào bằng chuột phải)* | Xem hồ sơ một khách: các đơn đã mua, sản phẩm đã mua, doanh thu theo ngày | "Cho tôi xem toàn bộ lịch sử mua của khách này" |

**Cách dùng thao tác lọc:**
- Góc trên phải mỗi trang có các **ô chọn lọc** (Tháng / Danh mục / Thành phố). Bấm vào để lọc — biểu đồ tự thay đổi theo.
- **Drill-through (xem chi tiết 1 khách):** sang trang *Khách hàng & Nhân viên* → bấm chuột phải vào tên một khách trong bảng "Khách hàng theo doanh thu" → chọn **Drill through → Chi tiết khách hàng**. Muốn quay lại → nút mũi tên **Back** góc trên trái.

### 6.6. Hỏi dữ liệu bằng câu tiếng tự nhiên (Q&A)

1. Trong Power BI Desktop, nhìn vào **Visualizations** (khung bên phải) → chọn biểu tượng **Q&A** (nếu không thấy: bấm dấu `…` ở đáy khung → *Restore default visuals*).
2. Gõ câu hỏi như tiếng Anh bình thường, ví dụ: `total revenue by month` → Power BI tự vẽ biểu đồ doanh thu theo tháng.
3. Một số câu gõ được ngay (dùng dữ liệu mẫu):

| Gõ câu này | Kết quả mong đợi |
|---|---|
| `total revenue` | 19.210.000 ₫ |
| `revenue by category as a donut chart` | Biểu đồ tròn theo danh mục (Giày dép 5,80 Tr lớn nhất) |
| `top 5 products by total revenue` | Giày chạy bộ 2,85 Tr đứng đầu |
| `low stock count` | 3 |
| `new customers vs returning customers by month` | T1: 4/0; T2: 2/2 … |

> Nếu tài khoản Power BI của bạn có sẵn **Copilot**, có thể nhập câu tiếng Việt: *"Tóm tắt doanh thu theo tháng và chỉ ra rủi ro tồn kho."* Kịch bản chi tiết + các câu hỏi tiếng Việt tương ứng nằm ở `docs/HUONG_DAN_THUC_HANH.md` mục 9.

---

## 7. Bước 5: Xem báo cáo và kịch bản demo thuyết trình

Dành cho lúc thuyết trình trước lớp (5 phút). **Trình tự 5 phút demo:**

| Phút | Bạn làm gì | Lời nói ngắn |
|---|---|---|
| 0:00–0:30 | Mở `index.html` (đã kết nối sẵn) — chỉ tab **Tạo đơn hàng** | "Đây là ứng dụng nhập liệu, ghi thẳng vào Supabase." |
| 0:30–1:15 | Nhập 1 đơn hàng mới (như Bước 5.3) → bấm **Lưu đơn hàng** → khoe thông báo xanh | "Hệ thống kiểm tra tồn kho, tạo đơn, trừ kho trong cùng một giao dịch." |
| 1:15–2:00 | Chuyển qua cửa sổ Supabase → **Table Editor** → `orders`, `inventory_logs` → thấy đơn mới + tồn kho giảm | "Dữ liệu thật đã nằm trong cơ sở dữ liệu." |
| 2:00–2:45 | Chuyển cửa sổ Power BI → bấm **Refresh** → KPI Doanh thu tăng lên tương ứng | "Báo cáo lấy dữ liệu sống từ cùng CSDL — vừa nhập đơn là báo cáo cập nhật." |
| 2:45–3:30 | Chỉ vào trang **Tổng quan** + bảng Top 5 | "Doanh thu, cơ cấu theo danh mục, thành phố, nhân viên." |
| 3:30–4:15 | Sang trang **Sản phẩm & Tồn kho**, chỉ bảng cảnh báo tồn thấp | "3 SKU sắp hết hàng → đề xuất nhập." |
| 4:15–5:00 | Sang trang **Khách hàng**, chuột phải 1 khách → **Drill through → Chi tiết khách hàng** | "Từ tổng quan đi sâu tới từng khách hàng chỉ với một cú chuột phải." |

### Phương án dự phòng khi mạng/phòng máy có sự cố

- Ảnh các trang báo cáo đã có sẵn trong `powerbi/evidence/`: `Page1_TongQuan.png`, `Page2_SanPham_TonKho.png`, `Page3_KhachHang.png`, `Model_StarSchema.png` — chiếu ảnh thay vì mở Power BI.
- Lưu sẵn file `nop-bai/Bao_Cao.pbix` đã refresh từ trước (mở không cần mạng).
- Kịch bản nói chi tiết hơn cho người thuyết trình + lời giải thích từng con số: `docs/HUONG_DAN_THUC_HANH.md` mục 9 (Q&A) và `powerbi/README.md` mục 4.

### Đối tượng và quyết định kinh doanh (để trả lời câu hỏi "báo cáo dùng làm gì?")

| Người dùng | Báo cáo họ hay xem | Quyết định cụ thể |
|---|---|---|
| Chủ cửa hàng / quản lý | Tổng quan điều hành | Đặt mục tiêu doanh thu tháng tới; xem MoM % có âm không mà điều chỉnh |
| Quản lý bán hàng | Top 5 / Top 10 sản phẩm; hiệu suất nhân viên | Tập trung nhập các SKU bán chạy; giao chỉ tiêu cho nhân viên |
| Nhân viên kho vận | Cảnh báo tồn kho thấp | Nhập gấp 3 SKU sắp đứt hàng (GD002, GD001, PK002); giảm giá sản phẩm tồn nhiều |
| Bộ phận marketing | Doanh thu theo thành phố; khách mới/quay lại | Chọn thành phố có doanh thu cao (Hà Nội) để đẩy khuyến mãi; kế hoạch giữ chân khách quay lại |

---

## 8. Bước 6: Đối chiếu số liệu và làm báo cáo Word

### 8.1. Vì sao phải đối chiếu số liệu?

Thầy cô sẽ đối chiếu: con số trên màn hình Power BI có **cùng nguồn** với CSDL Supabase không. Bảng "kiểm đối" dưới đây giúp bạn tự trả lời trước.

| Chỉ tiêu trên Power BI | Số đúng trên dữ liệu mẫu |
|---|---|
| Doanh thu (`Total Revenue`) | **19.210.000 ₫** |
| Số đơn đã hoàn tất (`Total Orders`) | **21** |
| Tổng sản phẩm đã bán (`Total Quantity`) | **54** |
| Giá trị trung bình mỗi đơn (`Avg Order Value`) | **914.762 ₫** (19.210.000 ÷ 21) |
| Khách hàng đã mua | **8** |
| Tăng trưởng tháng gần nhất so với tháng trước (`MoM Growth %`) | **−43,7%** |
| Giá trị tồn kho hiện tại (`Total Inventory Value`) | **361.880.000 ₫** |
| Số SKU tồn thấp (`Low Stock Count`) | **3** (GD002, GD001, PK002) |

Cách tự kiểm nhanh: ở Bước 4.3 bạn đã thấy `SELECT SUM(...)` ra `19210000`. Nếu Power BI cũng ra **19.210.000 ₫** → khớp. Bảng đầy đủ + ảnh chụp bảng đối chiếu: `powerbi/evidence/DAX_KiemDoi.png`. Số liệu thô dùng đối chiếu: `powerbi/evidence/data.json`.

### 8.2. Mảnh ghép báo cáo Word

Yêu cầu đề bài: **báo cáo tối đa 10 trang** (không tính bìa), bìa ghi đủ **MSSV + họ tên các thành viên**. Cứ "lắp" theo thứ tự 9 tiêu chí của đề (đề nằm ở `docs/yeu-cau-bai-tap-lon-cuoi-ky-nhom.md`):

| Mục báo cáo | Lấy nội dung từ đâu | Ảnh cần chèn |
|---|---|---|
| Bìa | Tên đề tài, môn học, danh sách thành viên + MSSV, giáo viên hướng dẫn, ngày | — |
| 1. Giới thiệu bài toán | Bản thân bạn viết 3–4 câu: cửa hàng thời trang cần quản lý đơn + xem doanh thu; phạm vi: 7 bảng; kiến trúc Supabase + web + Power BI | — |
| 2. Thiết kế CSDL + Đặc tả schema (2đ) | `database/supabase_schema_and_seed.sql` phần DDL + COMMENT; bảng cột/kiểu/PK/FK/ràng buộc | `database/erd_diagram.png` (để ở mục 4) |
| 3. Chuẩn hóa 3NF | Giải thích ngắn: 7 bảng đã tách để không lặp dữ liệu; đặc biệt `order_items.unit_price` là giá chốt lúc bán (không phải lỗi 3NF) | — |
| 4. ERD (1đ) | Quan hệ: 1 danh mục – nhiều sản phẩm; 1 khách – nhiều đơn; 1 đơn – nhiều dòng; … | `database/erd_diagram.png` |
| 5. Power BI — tích hợp + mô hình (1đ) | `powerbi/README.md` mục 2–3 (Power Query, star schema); bảng 8 công thức mẫu ở `docs/HUONG_DAN_THUC_HANH.md` mục 7.1 | `powerbi/evidence/Model_StarSchema.png` |
| 6. Power BI — báo cáo (1đ) | Ba trang báo cáo mô tả ở mục 6.5 | `Page1_TongQuan.png`, `Page2_SanPham_TonKho.png`, `Page3_KhachHang.png` (hoặc ảnh chụp màn hình thật của bạn) |
| 7. Ứng dụng kinh doanh (1đ) | Bảng "Người dùng → Báo cáo → Quyết định" ở mục 7 | — |
| 8. Nhập liệu, quy tắc & quy trình (1đ) | Mục 5.2–5.5 (nền tảng nhập liệu, các trường hợp chặn dữ liệu sai, quy tắc RLS). Lưu đồ đơn giản: *Nhập form → kiểm tra → ghi Supabase → báo cáo cập nhật* | Ảnh web app (xem mục 8.3) |
| 9. Web app & kết luận | Kiến trúc app 1 file, 4 tab (mục 5.2), kết quả thử nghiệm (mục 5.4–5.5), hạn chế | Ảnh web app |
| Phụ lục (nếu còn trang) | Bảng đối chiếu số liệu ở mục 8.1 | `powerbi/evidence/DAX_KiemDoi.png` |

> Font chữ/giãn dòng/đánh số trang: giữ Times New Roman 12–13, lề 2–2,5 cm, có mục lục và số trang — theo quy định trình bày của trường nếu có. **Mẹo kiểm độ dài:** đặt ảnh nhỏ lại (chiếm 1/3–1/2 trang), mỗi ảnh có dòng chú thích "Hình 1: …".

### 8.3. Ảnh chụp màn hình cần tự chụp (để chứng minh "của mình")

Thầy cô thích thấy ảnh **chụp thật từ máy bạn**. Gợi ý 5 ảnh:

1. **Web app — form tạo đơn hàng** đang điền dở (có 2 dòng sản phẩm và tổng tiền).
2. **Web app — thông báo lỗi** khi nhập số lượng vượt tồn kho.
3. **Web app — thông báo thành công** (toast xanh) + cửa sổ Supabase `Table Editor` bảng `orders`/`inventory_logs` bên cạnh.
4. **Supabase Table Editor** đang mở bảng `orders` (thấy 24 dòng) — chứng minh dữ liệu thật.
5. **Power BI — trang Tổng quan** (hoặc 3 trang báo cáo) sau khi Refresh.

Cách chụp nhanh trên Windows: `Win + Shift + S` → kéo chọn vùng → ảnh tự lưu vào clipboard → dán (`Ctrl+V`) thẳng vào Word. Trên Mac: `Cmd + Shift + 4`.

### 8.4. Lưu báo cáo vào đâu

Lưu cả bản Word và bản PDF vào thư mục `nop-bai/`:
- `nop-bai/Bao_Cao_Du_An_MIS.docx`
- `nop-bai/Bao_Cao_Du_An_MIS.pdf` (File → Save As / Export → PDF)

---

## 9. Bước 7: Nộp bài và thuyết trình

### 9.1. Cấu trúc thư mục nộp trên Microsoft Teams

Tạo một thư mục trên Teams, **đặt tên bằng họ tên nhóm trưởng** (đúng yêu cầu đề). Cách nhanh nhất: **copy cả thư mục `nop-bai/`** rồi bổ sung các file sau:

```
<Ho-ten-Nhom-truong>/
├── Bao_Cao_Du_An_MIS.docx          ← báo cáo Word (bắt buộc)
├── Bao_Cao_Du_An_MIS.pdf           ← bản PDF dự phòng
├── Slide_Thuyet_Trinh.pptx         ← slide thuyết trình (tự làm, 15–20 trang)
├── Bao_Cao.pbix                    ← file Power BI đã Save As ở Bước 6.4
├── database/                       ← (có thể chỉ nộp file SQL + ảnh ERD)
│   ├── supabase_schema_and_seed.sql
│   └── erd_diagram.png
├── index.html                      ← web app 1 file (để thầy cô mở thử)
└── Evidence/                       ← ảnh minh hoạ (từ powerbi/evidence + ảnh tự chụp)
```

### 9.2. Checklist trước khi bấm nộp

- [ ] Báo cáo Word **≤ 10 trang** (không tính bìa), bìa có **đủ MSSV + họ tên các thành viên**
- [ ] Báo cáo có **ảnh ERD** và **ảnh các trang báo cáo Power BI**
- [ ] File `.pbix` mở được trên máy khác (thử mở lại trên máy khác / máy phòng máy)
- [ ] `index.html` mở bằng trình duyệt, kết nối được Supabase (thử lại từ đầu bằng URL + key)
- [ ] Slide có phần Q&A với AI agent (kịch bản câu hỏi mẫu ở mục 6.6)
- [ ] Đã **thử chạy toàn bộ demo 5 phút** ít nhất 1 lần (mục 7)
- [ ] Đã chụp sẵn ảnh dự phòng (mục 7) phòng khi mạng lớp có sự cố
- [ ] Tên thư mục Teams = **họ tên nhóm trưởng**
- [ ] Nộp **trước deadline**

---

## 10. Câu hỏi thường gặp (FAQ)

**Hỏi: Tôi không rành máy tính, có làm được không?**
Được. Bạn chỉ cần đăng ký Supabase, copy-paste file SQL, mở 2 file bằng trình duyệt/Power BI. Không cần gõ lệnh dòng lệnh nào nếu chỉ làm demo. Toàn bộ thao tác nằm trong các bước 1–7 ở trên.

**Hỏi: File `index.html` nặng khoảng 0,7 MB, sao không mở trong Word?**
Đó là ứng dụng web đóng gói sẵn — **mở bằng trình duyệt** (Chrome/Edge/Firefox), đừng mở bằng Word. Nếu trình duyệt mở ra trang trắng: kiểm tra tên file còn đúng `index.html` và mở từ đúng thư mục gốc.

**Hỏi: Web app báo "Không kết nối được Supabase"?**
Ba lý do hay gặp: (1) URL gõ thiếu `https://` hoặc có dấu `/` thừa cuối; (2) dán thiếu khóa anon key (key dài, có thể bị cắt khi copy); (3) mạng/Proxy chặn. Kiểm tra lại, dán lại rồi bấm **Kết nối & kiểm tra**.

**Hỏi: Web app báo "Không có quyền thực hiện thao tác này"?**
Bạn đã dán **nhầm khóa secret** thay vì khóa công khai (publishable/anon) — kiểm tra lại; hoặc chưa chạy file SQL (mục 4.1) nên chưa có phân quyền. Chạy lại file SQL.

**Hỏi: Mở web app báo lỗi "Could not find the function … create_order"?**
Bạn chưa chạy phần cuối của file SQL (hoặc chạy lỗi giữa chừng). Mở SQL Editor, chạy lại **toàn bộ** `database/supabase_schema_and_seed.sql` từ đầu.

**Hỏi: Lỡ đã nhập thử nhiều đơn, số liệu Power BI lệch so với 19.210.000 ₫?**
Đúng rồi! Dữ liệu đã thay đổi do các đơn bạn nhập. Muốn trở về con số chuẩn để làm báo cáo → chạy lại file SQL (reset). Nhớ **Refresh** lại Power BI sau đó.

**Hỏi: Power BI Refresh báo timeout / không kết nối được?**
Bạn đang dùng địa chỉ `db.<mã>.supabase.co:5432` (chỉ có IPv6 — nhiều mạng không vào được). Hãy đổi tham số **Server** sang địa chỉ **pooler** `aws-0-....pooler.supabase.com:5432` (lấy ở hộp thoại **Connect → Session pooler** của Supabase), và nhớ User name phải là `postgres.<mã-project>` chứ không phải `postgres`.

**Hỏi: Power BI hỏi mật khẩu mỗi lần Refresh?**
Bình thường ở lần đầu. Nếu bị hỏi liên tục: **File → Options → Data source settings** → chọn nguồn PostgreSQL → *Edit Permissions* → nhập lại mật khẩu → OK.

**Hỏi: Không cài được Power BI Desktop (máy Mac/Linux)?**
Bạn vẫn làm được: tạo Supabase, chạy SQL, web app, viết báo cáo Word; dùng ảnh mẫu trong `powerbi/evidence/` để chèn (ghi rõ là ảnh minh hoạ). Bước lưu `.pbix` nhờ bạn/máy Windows trong nhóm làm hộ. Nếu bắt buộc phải tự làm, hãy mượn máy phòng máy tính.

**Hỏi: Power BI báo không mở được file `.pbip`?**
Bạn chưa bật tính năng Preview ở mục 6.1 (hoặc chưa khởi động lại Power BI sau khi bật). Làm lại bước 6.1.

**Hỏi: Tôi muốn biết chi tiết từng công thức DAX / cách dựng từng biểu đồ?**
Xem `docs/HUONG_DAN_THUC_HANH.md` mục 5–9 và `powerbi/DAX_Library.md` (bảng tra 39 công thức có giải thích tiếng Việt).

**Hỏi: Có cần Internet suốt lúc demo không?**
Có — Supabase là CSDL trên mây, nên cần mạng để web app ghi và Power BI Refresh. Nếu phòng thi không có mạng: dùng phương án dự phòng ảnh ở mục 7.

**Hỏi: Muốn xoá sạch project Supabase làm lại từ đầu?**
Vào **Project Settings → General → Delete project** (mất hết dữ liệu), rồi tạo project mới và làm lại từ Bước 1. Hoặc nhanh hơn: giữ project, chỉ chạy lại file SQL (reset dữ liệu về mẫu).

---

## 11. Dành cho người muốn sửa mã nguồn

Các bước dưới đây **không cần** để làm bài — chỉ dùng khi muốn thay đổi giao diện web, thêm measure/báo cáo Power BI, hay tái tạo ảnh evidence.

### 11.1. Sửa giao diện web app (React)

```bash
# Cần Node.js 22 (dùng nvm để chọn đúng phiên bản)
export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 22
cd webapp
pnpm install
pnpm dev                 # chạy thử giao diện ở chế độ phát triển
pnpm run lint            # kiểm tra lỗi code (oxlint)
pnpm run build:index     # build lại và ghi đè ../index.html (1 file duy nhất)
```

Sau khi `build:index`, mở lại `index.html` ở thư mục gốc để thấy thay đổi. Mã chính nằm ở `webapp/src/App.tsx` (4 tab + kiểm tra dữ liệu) và `webapp/src/lib/supabase.ts` (kết nối + thông báo lỗi).

### 11.2. Sửa mô hình / báo cáo Power BI

Các file `.tmdl` và `visual.json` trong `powerbi/` được **sinh tự động** từ script Python — đừng sửa tay (lần sinh sau sẽ ghi đè). Sửa trong generator rồi chạy lại:

```bash
python3 powerbi/tools/gen_model.py       # mô hình 7 bảng, 39 measure, 5 quan hệ
python3 powerbi/tools/gen_report.py      # 4 trang, 53 visual
python3 powerbi/tools/gen_dax_doc.py     # powerbi/DAX_Library.md
python3 powerbi/tools/validate_pbip.py   # BẮT BUỘC chạy sau khi sinh — phải báo "PBIP hợp lệ"
```

### 11.3. Tái tạo số liệu & ảnh evidence từ CSDL thật

```bash
# Cách 1: Postgres local trong Docker (container tên btl-pg)
python3 powerbi/tools/extract_data.py     # → powerbi/evidence/data.json
python3 powerbi/tools/render_evidence.py  # → powerbi/evidence/*.png

# Cách 2: trỏ tới Supabase (cần cài psql)
DATABASE_URL="postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require" \
  python3 powerbi/tools/extract_data.py
```

### 11.4. Sửa sơ đồ ERD

Sửa `database/erd_diagram.mmd` (cú pháp Mermaid) rồi render lại bằng Mermaid CLI:

```bash
npx -p @mermaid-js/mermaid-cli mmdc -i database/erd_diagram.mmd -o database/erd_diagram.png -w 2400 -b white
```

### 11.5. Quy ước cần biết khi sửa

- Đổi tên bảng/cột trong SQL → phải cập nhật đồng bộ ở `webapp/src/`, `database/erd_diagram.mmd`, generator trong `powerbi/tools/` (nếu không, ứng dụng và báo cáo sẽ lỗi).
- `orders` **không có** cột `total_amount` — doanh thu luôn tính từ `order_items.quantity * unit_price` (để giữ chuẩn 3NF).
- Ghi đơn/ghi sản phẩm phải qua RPC `create_order` / `create_product` (tự kiểm tồn kho + trừ kho + ghi nhật ký trong 1 giao dịch). Không ghi thẳng vào bảng `orders`/`order_items`/`products`.
- Chi tiết đầy đủ cho người phát triển: [`CLAUDE.md`](CLAUDE.md), [`powerbi/README.md`](powerbi/README.md), [`docs/HUONG_DAN_THUC_HANH.md`](docs/HUONG_DAN_THUC_HANH.md).

---

*Chúc bạn hoàn thành bài tập lớn tốt đẹp! Nếu gặp chỗ nào chưa rõ trong tài liệu này, hãy đối chiếu bảng lỗi chi tiết ở [`docs/HUONG_DAN_THUC_HANH.md`](docs/HUONG_DAN_THUC_HANH.md) mục 11 — phần lớn sự cố đều được liệt kê sẵn cách xử lý.*
