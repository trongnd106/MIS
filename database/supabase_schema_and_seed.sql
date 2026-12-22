-- =====================================================================
-- BÀI TẬP LỚN MIS — CSDL BÁN HÀNG THỜI TRANG "MIS STORE" TRÊN SUPABASE
-- File: supabase_schema_and_seed.sql
-- Nội dung: 7 bảng chuẩn 3NF + ràng buộc + index + COMMENT metadata
--           + RLS + view + RPC create_order + dữ liệu mẫu 24 đơn hàng
-- Cách dùng: Supabase Dashboard → SQL Editor → dán toàn bộ file → Run
--            (File chạy idempotent: xoá và tạo lại toàn bộ từ đầu)
-- =====================================================================

begin;

-- ---------------------------------------------------------------------
-- 0. DỌN DẸN (xoá theo thứ tự phụ thuộc)
-- ---------------------------------------------------------------------
drop view if exists public.v_order_summary;
drop function if exists public.create_order(bigint, bigint, jsonb);
drop function if exists public.create_product(bigint, text, text, text, numeric, integer, integer);
drop table if exists public.inventory_logs cascade;
drop table if exists public.order_items cascade;
drop table if exists public.orders cascade;
drop table if exists public.products cascade;
drop table if exists public.employees cascade;
drop table if exists public.customers cascade;
drop table if exists public.categories cascade;

-- =====================================================================
-- 1. DDL — 7 BẢNG CHUẨN 3NF
--    Quy ước: PK bigint GENERATED ALWAYS AS IDENTITY, text cho chuỗi,
--    numeric(12,2) cho tiền, timestamptz cho thời gian, boolean cho cờ.
-- =====================================================================

-- 1.1 categories — Danh mục sản phẩm
create table public.categories (
  category_id bigint generated always as identity primary key,
  name        text not null,
  description text,
  created_at  timestamptz not null default now(),
  constraint uq_categories_name unique (name)
);

-- 1.2 products — Sản phẩm (tồn kho hiện tại là trạng thái dẫn xuất từ inventory_logs)
create table public.products (
  product_id     bigint generated always as identity primary key,
  category_id    bigint not null references public.categories (category_id) on delete restrict,
  sku            text not null,
  name           text not null,
  description    text,
  unit_price     numeric(12,2) not null,
  stock_quantity integer not null default 0,
  reorder_level  integer not null default 10,
  is_active      boolean not null default true,
  created_at     timestamptz not null default now(),
  constraint uq_products_sku unique (sku),
  constraint ck_products_unit_price_positive check (unit_price > 0),
  constraint ck_products_stock_non_negative check (stock_quantity >= 0),
  constraint ck_products_reorder_non_negative check (reorder_level >= 0)
);

-- 1.3 customers — Khách hàng
create table public.customers (
  customer_id bigint generated always as identity primary key,
  full_name   text not null,
  phone       text not null,
  email       text,
  city        text,
  created_at  timestamptz not null default now(),
  constraint uq_customers_phone unique (phone),
  constraint uq_customers_email unique (email),
  constraint ck_customers_phone_format check (phone ~ '^0[0-9]{9}$'),
  constraint ck_customers_email_format check (email is null or email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$')
);

-- 1.4 employees — Nhân viên
create table public.employees (
  employee_id bigint generated always as identity primary key,
  employee_code text not null,
  full_name   text not null,
  role        text not null,
  phone       text not null,
  email       text,
  hired_at    date not null default current_date,
  is_active   boolean not null default true,
  constraint uq_employees_code unique (employee_code),
  constraint uq_employees_phone unique (phone),
  constraint uq_employees_email unique (email),
  constraint ck_employees_role check (role in ('Bán hàng', 'Quản lý cửa hàng', 'Kho vận')),
  constraint ck_employees_phone_format check (phone ~ '^0[0-9]{9}$')
);

-- 1.5 orders — Đầu đơn hàng (không lưu total_amount: cột dẫn xuất, tránh dư thừa 3NF)
create table public.orders (
  order_id    bigint generated always as identity primary key,
  order_code  text not null default ('HD-' || to_char(now(), 'YYYYMMDD') || '-' || upper(substr(md5(random()::text), 1, 6))),
  customer_id bigint not null references public.customers (customer_id) on delete restrict,
  employee_id bigint not null references public.employees (employee_id) on delete restrict,
  order_date  timestamptz not null default now(),
  status      text not null default 'completed',
  note        text,
  created_at  timestamptz not null default now(),
  constraint uq_orders_code unique (order_code),
  constraint ck_orders_status check (status in ('pending', 'completed', 'cancelled'))
);

-- 1.6 order_items — Dòng chi tiết đơn (bảng N-N orders ↔ products)
--     unit_price là giá chốt tại thời điểm bán (cột lịch sử, không phụ thuộc bắc cầu)
create table public.order_items (
  order_id   bigint not null references public.orders (order_id) on delete cascade,
  product_id bigint not null references public.products (product_id) on delete restrict,
  quantity   integer not null,
  unit_price numeric(12,2) not null,
  constraint pk_order_items primary key (order_id, product_id),
  constraint ck_order_items_quantity_positive check (quantity > 0),
  constraint ck_order_items_unit_price_positive check (unit_price > 0)
);

-- 1.7 inventory_logs — Nhật ký biến động tồn kho (nguồn sự thật của tồn kho)
create table public.inventory_logs (
  log_id           bigint generated always as identity primary key,
  product_id       bigint not null references public.products (product_id) on delete restrict,
  order_id         bigint references public.orders (order_id) on delete set null,
  change_qty       integer not null,
  transaction_type text not null,
  note             text,
  created_at       timestamptz not null default now(),
  constraint ck_inventory_type check (transaction_type in ('import', 'sale', 'adjustment', 'return')),
  constraint ck_inventory_change_qty_non_zero check (change_qty <> 0),
  constraint ck_inventory_change_qty_sign check (
    (transaction_type in ('import', 'return') and change_qty > 0)
    or (transaction_type = 'sale' and change_qty < 0)
    or (transaction_type = 'adjustment' and change_qty <> 0)
  )
);

-- =====================================================================
-- 2. INDEX CHO KHÓA NGOẠI & TRUY VẤN THƯỜNG DÙNG
--    (Postgres không tự tạo index cho FK)
-- =====================================================================
create index idx_products_category_id       on public.products (category_id);
create index idx_orders_customer_id         on public.orders (customer_id);
create index idx_orders_employee_id         on public.orders (employee_id);
create index idx_orders_order_date          on public.orders (order_date);
create index idx_order_items_product_id     on public.order_items (product_id);
create index idx_inventory_logs_product_id  on public.inventory_logs (product_id);
create index idx_inventory_logs_order_id    on public.inventory_logs (order_id);
create index idx_inventory_logs_created_at  on public.inventory_logs (created_at);

-- Index bộ phận cho cảnh báo tồn kho thấp
create index idx_products_low_stock on public.products (stock_quantity)
  where is_active and stock_quantity <= reorder_level;

-- =====================================================================
-- 3. METADATA — COMMENT CHO BẢNG & CỘT
-- =====================================================================
comment on table public.categories is 'Danh mục sản phẩm (1 danh mục có nhiều sản phẩm)';
comment on column public.categories.category_id is 'PK — định danh danh mục';
comment on column public.categories.name is 'Tên danh mục, UNIQUE';
comment on column public.categories.description is 'Mô tả danh mục';
comment on column public.categories.created_at is 'Thời điểm tạo bản ghi';

comment on table public.products is 'Sản phẩm thời trang; stock_quantity là tồn kho hiện tại (dẫn xuất từ inventory_logs)';
comment on column public.products.product_id is 'PK — định danh sản phẩm';
comment on column public.products.category_id is 'FK → categories.category_id';
comment on column public.products.sku is 'Mã sản phẩm nội bộ, UNIQUE';
comment on column public.products.name is 'Tên sản phẩm';
comment on column public.products.description is 'Mô tả sản phẩm';
comment on column public.products.unit_price is 'Giá bán niêm yết hiện tại (VND), CHECK > 0';
comment on column public.products.stock_quantity is 'Tồn kho hiện tại, CHECK >= 0';
comment on column public.products.reorder_level is 'Ngưỡng cảnh báo tồn kho thấp';
comment on column public.products.is_active is 'Sản phẩm còn kinh doanh (true) hay ngừng bán (false)';
comment on column public.products.created_at is 'Thời điểm tạo bản ghi';

comment on table public.customers is 'Khách hàng của cửa hàng';
comment on column public.customers.customer_id is 'PK — định danh khách hàng';
comment on column public.customers.full_name is 'Họ và tên khách hàng';
comment on column public.customers.phone is 'Số điện thoại 10 số bắt đầu bằng 0, UNIQUE';
comment on column public.customers.email is 'Email, UNIQUE, kiểm tra định dạng';
comment on column public.customers.city is 'Tỉnh/thành phố';
comment on column public.customers.created_at is 'Thời điểm tạo bản ghi';

comment on table public.employees is 'Nhân viên bán hàng / quản lý / kho vận';
comment on column public.employees.employee_id is 'PK — định danh nhân viên';
comment on column public.employees.employee_code is 'Mã nhân viên (VD: NV001), UNIQUE';
comment on column public.employees.full_name is 'Họ và tên nhân viên';
comment on column public.employees.role is 'Vai trò: Bán hàng / Quản lý cửa hàng / Kho vận';
comment on column public.employees.phone is 'Số điện thoại 10 số, UNIQUE';
comment on column public.employees.email is 'Email công việc, UNIQUE';
comment on column public.employees.hired_at is 'Ngày vào làm';
comment on column public.employees.is_active is 'Còn làm việc hay đã nghỉ';

comment on table public.orders is 'Đầu đơn hàng; tổng tiền được tính từ order_items (không lưu dư thừa)';
comment on column public.orders.order_id is 'PK — định danh đơn hàng';
comment on column public.orders.order_code is 'Mã đơn hiển thị (VD: HD-2025-001), UNIQUE';
comment on column public.orders.customer_id is 'FK → customers.customer_id';
comment on column public.orders.employee_id is 'FK → employees.employee_id (nhân viên bán)';
comment on column public.orders.order_date is 'Thời điểm đặt hàng (có múi giờ)';
comment on column public.orders.status is 'Trạng thái: pending / completed / cancelled';
comment on column public.orders.note is 'Ghi chú đơn hàng';
comment on column public.orders.created_at is 'Thời điểm ghi nhận vào hệ thống';

comment on table public.order_items is 'Dòng chi tiết đơn (N-N orders ↔ products), PK tổ hợp (order_id, product_id)';
comment on column public.order_items.order_id is 'FK → orders.order_id, PK thành phần';
comment on column public.order_items.product_id is 'FK → products.product_id, PK thành phần';
comment on column public.order_items.quantity is 'Số lượng bán, CHECK > 0';
comment on column public.order_items.unit_price is 'Giá bán chốt tại thời điểm bán (cột lịch sử, CHECK > 0)';

comment on table public.inventory_logs is 'Nhật ký biến động tồn kho: nhập hàng, xuất bán, điều chỉnh, trả hàng';
comment on column public.inventory_logs.log_id is 'PK — định danh bản ghi log';
comment on column public.inventory_logs.product_id is 'FK → products.product_id';
comment on column public.inventory_logs.order_id is 'FK → orders.order_id (NULL nếu không gắn đơn, VD nhập hàng)';
comment on column public.inventory_logs.change_qty is 'Số lượng thay đổi: dương = tăng, âm = giảm';
comment on column public.inventory_logs.transaction_type is 'Loại giao dịch: import / sale / adjustment / return';
comment on column public.inventory_logs.note is 'Diễn giải giao dịch';
comment on column public.inventory_logs.created_at is 'Thời điểm phát sinh giao dịch';

-- =====================================================================
-- 4. VIEW TỔNG HỢP ĐƠN HÀNG (dùng cho app & Power BI kiểm đối)
-- =====================================================================
create view public.v_order_summary
with (security_invoker = true) as
select
  o.order_id,
  o.order_code,
  o.order_date,
  o.status,
  c.full_name as customer_name,
  e.full_name as employee_name,
  p.sku,
  p.name as product_name,
  cat.name as category_name,
  oi.quantity,
  oi.unit_price,
  (oi.quantity * oi.unit_price) as line_total
from public.orders o
join public.customers c on c.customer_id = o.customer_id
join public.employees e on e.employee_id = o.employee_id
join public.order_items oi on oi.order_id = o.order_id
join public.products p on p.product_id = oi.product_id
join public.categories cat on cat.category_id = p.category_id;

comment on view public.v_order_summary is 'View dòng chi tiết đơn hàng kèm tên khách, nhân viên, sản phẩm, danh mục và thành tiền';

-- =====================================================================
-- 5. DỮ LIỆU MẪU
-- =====================================================================

-- 5.1 Danh mục (5)
insert into public.categories (name, description) values
  ('Áo thun',  'Áo thun các loại: basic, polo, oversize'),
  ('Quần jean','Quần jean nam nữ: slim, baggy, short'),
  ('Áo khoác','Áo khoác bomber, denim, gió'),
  ('Giày dép', 'Giày sneaker, chạy bộ, dép sandal'),
  ('Phụ kiện', 'Nón, balo, thắt lưng');

-- 5.2 Sản phẩm (15) — stock_quantity khởi tạo là tồn kho khai báo ban đầu
insert into public.products (category_id, sku, name, description, unit_price, stock_quantity, reorder_level, is_active)
select c.category_id, v.sku, v.name, v.description, v.unit_price, v.stock, v.reorder_level, true
from (values
  ('Áo thun',  'AT001', 'Áo thun cotton basic',    'Áo thun nam nữ cotton 100%',        150000, 100, 10),
  ('Áo thun',  'AT002', 'Áo thun polo',            'Áo thun có cổ polo',                220000, 100, 10),
  ('Áo thun',  'AT003', 'Áo thun oversize',        'Áo thun dáng rộng unisex',          180000, 100, 10),
  ('Quần jean','QJ001', 'Quần jean slim',          'Quần jean ống suông ôm',            450000, 100, 10),
  ('Quần jean','QJ002', 'Quần jean baggy',         'Quần jean ống rộng',                520000, 100, 10),
  ('Quần jean','QJ003', 'Quần jean short',         'Quần jean ngắn',                    320000, 100, 10),
  ('Áo khoác', 'AK001', 'Áo khoác bomber',         'Áo khoác bomber chống gió',         650000,  12, 10),
  ('Áo khoác', 'AK002', 'Áo khoác denim',          'Áo khoác jean',                     580000, 100, 10),
  ('Áo khoác', 'AK003', 'Áo khoác gió',            'Áo khoác gió thể thao',             420000, 100, 10),
  ('Giày dép', 'GD001', 'Giày sneaker trắng',      'Giày sneaker da màu trắng',         850000,  10, 10),
  ('Giày dép', 'GD002', 'Giày chạy bộ',            'Giày chạy bộ đế êm',                950000,   8,  6),
  ('Giày dép', 'GD003', 'Dép sandal',              'Dép quai ngang',                    250000, 100, 10),
  ('Phụ kiện', 'PK001', 'Nón lưỡi trai',           'Nón lưỡi trai vải',                 120000, 100, 20),
  ('Phụ kiện', 'PK002', 'Balo thời trang',         'Balo chống nước 20L',               480000,  15, 10),
  ('Phụ kiện', 'PK003', 'Thắt lưng da',            'Thắt lưng da bò',                   280000, 100, 10)
) as v(category_name, sku, name, description, unit_price, stock, reorder_level)
join public.categories c on c.name = v.category_name;

-- 5.3 Khách hàng (8)
insert into public.customers (full_name, phone, email, city) values
  ('Nguyễn Văn An',  '0901110001', 'an.nguyen@example.com',   'Hà Nội'),
  ('Trần Thị Bình',  '0901110002', 'binh.tran@example.com',   'TP. Hồ Chí Minh'),
  ('Lê Hoàng Cường', '0901110003', 'cuong.le@example.com',    'Đà Nẵng'),
  ('Phạm Thu Dung',  '0901110004', 'dung.pham@example.com',   'Hải Phòng'),
  ('Hoàng Minh Đức', '0901110005', 'duc.hoang@example.com',   'Cần Thơ'),
  ('Vũ Ngọc Hà',     '0901110006', 'ha.vu@example.com',       'Hà Nội'),
  ('Đặng Quốc Huy',  '0901110007', 'huy.dang@example.com',    'TP. Hồ Chí Minh'),
  ('Bùi Thảo Linh',  '0901110008', 'linh.bui@example.com',    'Huế');

-- 5.4 Nhân viên (4)
insert into public.employees (employee_code, full_name, role, phone, email, hired_at) values
  ('NV001', 'Nguyễn Thị Mai',  'Bán hàng',          '0911110001', 'mai.nguyen@misstore.vn',  '2023-03-01'),
  ('NV002', 'Trần Quốc Bảo',   'Bán hàng',          '0911110002', 'bao.tran@misstore.vn',    '2023-08-15'),
  ('NV003', 'Lê Thị Hồng',     'Quản lý cửa hàng',  '0911110003', 'hong.le@misstore.vn',     '2022-01-10'),
  ('NV004', 'Phạm Văn Long',   'Kho vận',           '0911110004', 'long.pham@misstore.vn',   '2023-11-20');

-- 5.5 Đơn hàng (24 đơn, trải từ 01/2025 đến 06/2025)
--     Trạng thái: 21 completed, 1 pending, 2 cancelled
insert into public.orders (order_code, customer_id, employee_id, order_date, status, note)
select v.order_code, c.customer_id, e.employee_id, v.order_date::timestamptz, v.status, v.note
from (values
  ('HD-2025-001', 'an.nguyen@example.com',  '0911110001', '2025-01-08 09:30:00+07', 'completed', null),
  ('HD-2025-002', 'binh.tran@example.com',  '0911110002', '2025-01-15 14:15:00+07', 'completed', null),
  ('HD-2025-003', 'cuong.le@example.com',   '0911110001', '2025-01-22 10:05:00+07', 'completed', null),
  ('HD-2025-004', 'dung.pham@example.com',  '0911110003', '2025-01-29 16:45:00+07', 'completed', null),
  ('HD-2025-005', 'duc.hoang@example.com',  '0911110002', '2025-02-05 09:10:00+07', 'completed', null),
  ('HD-2025-006', 'an.nguyen@example.com',  '0911110001', '2025-02-12 11:20:00+07', 'completed', null),
  ('HD-2025-007', 'ha.vu@example.com',      '0911110004', '2025-02-19 15:00:00+07', 'completed', null),
  ('HD-2025-008', 'binh.tran@example.com',  '0911110003', '2025-02-26 10:40:00+07', 'completed', null),
  ('HD-2025-009', 'huy.dang@example.com',   '0911110002', '2025-03-04 09:25:00+07', 'completed', null),
  ('HD-2025-010', 'cuong.le@example.com',   '0911110001', '2025-03-11 14:30:00+07', 'completed', null),
  ('HD-2025-011', 'linh.bui@example.com',   '0911110004', '2025-03-18 16:10:00+07', 'completed', null),
  ('HD-2025-012', 'duc.hoang@example.com',  '0911110004', '2025-03-25 10:50:00+07', 'completed', null),
  ('HD-2025-013', 'ha.vu@example.com',      '0911110002', '2025-04-02 09:05:00+07', 'completed', null),
  ('HD-2025-014', 'an.nguyen@example.com',  '0911110003', '2025-04-09 13:40:00+07', 'completed', null),
  ('HD-2025-015', 'dung.pham@example.com',  '0911110001', '2025-04-16 15:25:00+07', 'pending',   'Chờ xác nhận thanh toán'),
  ('HD-2025-016', 'huy.dang@example.com',   '0911110004', '2025-04-23 10:15:00+07', 'completed', null),
  ('HD-2025-017', 'binh.tran@example.com',  '0911110002', '2025-04-30 11:55:00+07', 'completed', null),
  ('HD-2025-018', 'linh.bui@example.com',   '0911110003', '2025-05-07 09:45:00+07', 'completed', null),
  ('HD-2025-019', 'cuong.le@example.com',   '0911110001', '2025-05-14 14:05:00+07', 'cancelled', 'Khách đổi ý'),
  ('HD-2025-020', 'duc.hoang@example.com',  '0911110002', '2025-05-21 16:30:00+07', 'completed', null),
  ('HD-2025-021', 'ha.vu@example.com',      '0911110003', '2025-05-28 10:25:00+07', 'completed', null),
  ('HD-2025-022', 'dung.pham@example.com',  '0911110001', '2025-06-04 09:15:00+07', 'completed', null),
  ('HD-2025-023', 'huy.dang@example.com',   '0911110004', '2025-06-11 15:40:00+07', 'completed', null),
  ('HD-2025-024', 'linh.bui@example.com',   '0911110002', '2025-06-18 11:05:00+07', 'cancelled', 'Hết hàng, khách huỷ đơn')
) as v(order_code, customer_email, employee_phone, order_date, status, note)
join public.customers c on c.email = v.customer_email
join public.employees e on e.phone = v.employee_phone;

-- 5.6 Chi tiết đơn hàng (47 dòng)
insert into public.order_items (order_id, product_id, quantity, unit_price)
select o.order_id, p.product_id, v.quantity, p.unit_price
from (values
  ('HD-2025-001', 'AT001', 2), ('HD-2025-001', 'GD001', 1),
  ('HD-2025-002', 'QJ001', 1), ('HD-2025-002', 'PK001', 2),
  ('HD-2025-003', 'AK001', 1),
  ('HD-2025-004', 'AT002', 2), ('HD-2025-004', 'PK002', 1),
  ('HD-2025-005', 'QJ002', 1), ('HD-2025-005', 'AT003', 1),
  ('HD-2025-006', 'GD002', 1), ('HD-2025-006', 'GD003', 2),
  ('HD-2025-007', 'PK003', 1), ('HD-2025-007', 'AT001', 1),
  ('HD-2025-008', 'AK002', 1), ('HD-2025-008', 'QJ001', 1),
  ('HD-2025-009', 'AT002', 1), ('HD-2025-009', 'QJ003', 1),
  ('HD-2025-010', 'GD001', 1), ('HD-2025-010', 'PK001', 1), ('HD-2025-010', 'AT001', 1),
  ('HD-2025-011', 'AK003', 1), ('HD-2025-011', 'PK002', 1),
  ('HD-2025-012', 'QJ002', 1), ('HD-2025-012', 'QJ001', 1),
  ('HD-2025-013', 'AT003', 2), ('HD-2025-013', 'PK003', 1),
  ('HD-2025-014', 'GD002', 1), ('HD-2025-014', 'AT002', 1),
  ('HD-2025-015', 'AK001', 1),
  ('HD-2025-016', 'AT001', 3), ('HD-2025-016', 'GD003', 2),
  ('HD-2025-017', 'QJ003', 1), ('HD-2025-017', 'PK001', 3),
  ('HD-2025-018', 'AK002', 1), ('HD-2025-018', 'PK002', 1),
  ('HD-2025-019', 'GD001', 1), ('HD-2025-019', 'AT002', 1),
  ('HD-2025-020', 'AT003', 1), ('HD-2025-020', 'QJ001', 1), ('HD-2025-020', 'PK003', 1),
  ('HD-2025-021', 'GD002', 1), ('HD-2025-021', 'AK003', 1),
  ('HD-2025-022', 'PK002', 2), ('HD-2025-022', 'AT001', 1),
  ('HD-2025-023', 'QJ002', 1), ('HD-2025-023', 'GD003', 1),
  ('HD-2025-024', 'AK001', 1)
) as v(order_code, sku, quantity)
join public.orders o on o.order_code = v.order_code
join public.products p on p.sku = v.sku;

-- 5.7 Nhật ký tồn kho
-- (a) Tồn kho khai báo ban đầu = 'import' cho từng sản phẩm
insert into public.inventory_logs (product_id, change_qty, transaction_type, note, created_at)
select product_id, stock_quantity, 'import', 'Tồn kho khai báo ban đầu', '2025-01-02 08:00:00+07'
from public.products;

-- (b) Xuất bán cho các đơn completed (đơn pending/cancelled không trừ kho)
insert into public.inventory_logs (product_id, order_id, change_qty, transaction_type, note, created_at)
select oi.product_id, oi.order_id, -oi.quantity, 'sale', 'Xuất bán theo đơn ' || o.order_code, o.order_date
from public.order_items oi
join public.orders o on o.order_id = oi.order_id
where o.status = 'completed';

-- (c) 2 giao dịch điều chỉnh kiểm kê
insert into public.inventory_logs (product_id, change_qty, transaction_type, note, created_at)
select p.product_id, v.change_qty, 'adjustment', v.note, '2025-06-20 17:00:00+07'::timestamptz
from (values
  ('AT003', -2, 'Điều chỉnh giảm do hàng lỗi'),
  ('QJ001',  3, 'Kiểm kê tăng')
) as v(sku, change_qty, note)
join public.products p on p.sku = v.sku;

-- (d) Đồng bộ tồn kho hiện tại = tổng biến động từ nhật ký
update public.products p
set stock_quantity = coalesce((
  select sum(l.change_qty)::integer
  from public.inventory_logs l
  where l.product_id = p.product_id
), 0);

-- =====================================================================
-- 6. RPC create_order — GHI ĐƠN + TRỪ TỒN KHO ATOMICALLY
--    SECURITY DEFINER để anon không cần quyền INSERT trực tiếp vào
--    orders/order_items/products mà vẫn ghi đơn an toàn qua 1 transaction.
--    - Kiểm tra tồn kho với SELECT ... FOR UPDATE (chống race condition)
--    - Nếu bất kỳ dòng nào thiếu hàng → RAISE EXCEPTION → rollback toàn bộ
-- =====================================================================
create or replace function public.create_order(
  p_customer_id bigint,
  p_employee_id bigint,
  p_items       jsonb
)
returns bigint
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_order_id   bigint;
  v_order_code text;
  v_item       record;
  v_product    record;
  v_seen       bigint[] := '{}';
begin
  -- 1. Kiểm tra đầu vào
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'Đơn hàng phải có ít nhất một sản phẩm' using errcode = '22023';
  end if;

  if not exists (select 1 from public.customers where customer_id = p_customer_id) then
    raise exception 'Khách hàng không tồn tại (customer_id = %)', p_customer_id using errcode = '23503';
  end if;

  if not exists (select 1 from public.employees where employee_id = p_employee_id) then
    raise exception 'Nhân viên không tồn tại (employee_id = %)', p_employee_id using errcode = '23503';
  end if;

  -- 2. Tạo đầu đơn (DEFAULT sinh mã tạm tránh trùng, sau đó đặt mã hiển thị HD-YYYY-NNN)
  insert into public.orders (customer_id, employee_id, status)
  values (p_customer_id, p_employee_id, 'completed')
  returning order_id, order_code into v_order_id, v_order_code;

  v_order_code := 'HD-' || to_char(current_date, 'YYYY') || '-' || lpad(v_order_id::text, 3, '0');
  update public.orders set order_code = v_order_code where order_id = v_order_id;

  -- 3. Duyệt từng dòng hàng
  for v_item in
    select x.product_id, x.quantity
    from jsonb_to_recordset(p_items) as x(product_id bigint, quantity integer)
  loop
    if v_item.product_id is null or v_item.product_id = any(v_seen) then
      raise exception 'Sản phẩm bị trùng hoặc không hợp lệ trong đơn' using errcode = '22023';
    end if;
    v_seen := v_seen || v_item.product_id;

    if v_item.quantity is null or v_item.quantity <= 0 then
      raise exception 'Số lượng sản phẩm % phải là số nguyên dương', v_item.product_id using errcode = '22023';
    end if;

    -- Khoá dòng sản phẩm để tránh 2 đơn đồng thời cùng trừ một tồn kho
    select product_id, name, unit_price, stock_quantity, is_active
      into v_product
      from public.products
     where product_id = v_item.product_id
       for update;

    if not found then
      raise exception 'Sản phẩm % không tồn tại', v_item.product_id using errcode = '23503';
    end if;

    if not v_product.is_active then
      raise exception 'Sản phẩm "%" đã ngừng kinh doanh', v_product.name using errcode = '23514';
    end if;

    if v_product.stock_quantity < v_item.quantity then
      raise exception 'Sản phẩm "%" không đủ tồn kho (còn %, yêu cầu %)',
        v_product.name, v_product.stock_quantity, v_item.quantity
        using errcode = '23514';
    end if;

    insert into public.order_items (order_id, product_id, quantity, unit_price)
    values (v_order_id, v_product.product_id, v_item.quantity, v_product.unit_price);

    update public.products
       set stock_quantity = stock_quantity - v_item.quantity
     where product_id = v_product.product_id;

    insert into public.inventory_logs (product_id, order_id, change_qty, transaction_type, note)
    values (v_product.product_id, v_order_id, -v_item.quantity, 'sale', 'Xuất bán theo đơn ' || v_order_code);
  end loop;

  return v_order_id;
end;
$$;

comment on function public.create_order(bigint, bigint, jsonb) is
  'RPC tạo đơn hàng completed + chi tiết + trừ tồn kho + ghi inventory_logs trong 1 transaction; chặn khi thiếu hàng';

revoke all on function public.create_order(bigint, bigint, jsonb) from public;
grant execute on function public.create_order(bigint, bigint, jsonb) to anon, authenticated;

-- =====================================================================
-- 6b. RPC create_product — THÊM SẢN PHẨM + TỒN KHO BAN ĐẦU ATOMICALLY
--     Giữ tồn kho luôn khớp với inventory_logs (không cho ghi lệch 2 bước)
-- =====================================================================
create or replace function public.create_product(
  p_category_id   bigint,
  p_sku           text,
  p_name          text,
  p_description   text,
  p_unit_price    numeric,
  p_reorder_level integer,
  p_initial_stock integer
)
returns bigint
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_product_id bigint;
begin
  if p_initial_stock is null or p_initial_stock < 0 then
    raise exception 'Tồn kho ban đầu phải >= 0' using errcode = '22023';
  end if;

  if not exists (select 1 from public.categories where category_id = p_category_id) then
    raise exception 'Danh mục không tồn tại (category_id = %)', p_category_id using errcode = '23503';
  end if;

  insert into public.products (category_id, sku, name, description, unit_price, stock_quantity, reorder_level)
  values (p_category_id, upper(trim(p_sku)), trim(p_name), p_description, p_unit_price, 0, coalesce(p_reorder_level, 10))
  returning product_id into v_product_id;

  if p_initial_stock > 0 then
    insert into public.inventory_logs (product_id, change_qty, transaction_type, note)
    values (v_product_id, p_initial_stock, 'import', 'Tồn kho khai báo ban đầu');

    update public.products
       set stock_quantity = p_initial_stock
     where product_id = v_product_id;
  end if;

  return v_product_id;
end;
$$;

comment on function public.create_product(bigint, text, text, text, numeric, integer, integer) is
  'RPC thêm sản phẩm mới kèm tồn kho ban đầu và ghi inventory_logs import trong 1 transaction';

revoke all on function public.create_product(bigint, text, text, text, numeric, integer, integer) from public;
grant execute on function public.create_product(bigint, text, text, text, numeric, integer, integer) to anon, authenticated;

-- =====================================================================
-- 7. ROW LEVEL SECURITY (RLS)
--    Phạm vi demo học tập: role anon/authenticated ĐƯỢC ĐỌC tất cả,
--    CHỈ ĐƯỢC INSERT trực tiếp customers (form khách hàng).
--    Mọi ghi dữ liệu khác đi qua RPC SECURITY DEFINER:
--      - create_order   : orders + order_items + trừ tồn kho + inventory_logs
--      - create_product : products + tồn kho ban đầu + inventory_logs
--    → anon KHÔNG thể sửa tồn kho hay ghi đơn lệch khỏi nhật ký.
-- =====================================================================
alter table public.categories     enable row level security;
alter table public.products       enable row level security;
alter table public.customers      enable row level security;
alter table public.employees      enable row level security;
alter table public.orders         enable row level security;
alter table public.order_items    enable row level security;
alter table public.inventory_logs enable row level security;

-- Quyền bảng tối thiểu (thu hồi mặc định rộng rồi cấp lại đúng nhu cầu)
revoke all on public.categories, public.products, public.customers, public.employees,
              public.orders, public.order_items, public.inventory_logs
  from anon, authenticated;

grant select on public.categories, public.products, public.customers, public.employees,
                public.orders, public.order_items, public.inventory_logs, public.v_order_summary
  to anon, authenticated;

grant insert on public.customers to anon, authenticated;
-- Không cấp INSERT/UPDATE/DELETE trực tiếp cho products, inventory_logs, orders, order_items.

grant usage, select on all sequences in schema public to anon, authenticated;

-- Policies: SELECT toàn bộ cho cả 7 bảng
create policy categories_select_all     on public.categories     for select to anon, authenticated using (true);
create policy products_select_all       on public.products       for select to anon, authenticated using (true);
create policy customers_select_all      on public.customers      for select to anon, authenticated using (true);
create policy employees_select_all      on public.employees      for select to anon, authenticated using (true);
create policy orders_select_all         on public.orders         for select to anon, authenticated using (true);
create policy order_items_select_all    on public.order_items    for select to anon, authenticated using (true);
create policy inventory_logs_select_all on public.inventory_logs for select to anon, authenticated using (true);

-- Policies: INSERT cho bảng khách hàng (form nhập trực tiếp)
create policy customers_insert_anon on public.customers for insert to anon, authenticated with check (true);

-- Lưu ý: products / inventory_logs / orders / order_items / categories / employees
-- KHÔNG có policy INSERT/UPDATE/DELETE → mọi ghi trực tiếp từ anon bị RLS chặn;
-- ghi đơn/ghi sản phẩm bắt buộc qua RPC create_order / create_product.

-- =====================================================================
-- 8. KIỂM TRA NHANH (chạy tay sau khi seed — không tự động thực thi)
-- =====================================================================
-- select 'categories' t, count(*) from public.categories
-- union all select 'products', count(*) from public.products
-- union all select 'customers', count(*) from public.customers
-- union all select 'employees', count(*) from public.employees
-- union all select 'orders', count(*) from public.orders            -- kỳ vọng 24
-- union all select 'order_items', count(*) from public.order_items  -- kỳ vọng 47
-- union all select 'inventory_logs', count(*) from public.inventory_logs;
--
-- -- Doanh thu các đơn completed (dùng để kiểm đối Power BI)
-- select sum(oi.quantity * oi.unit_price) as total_revenue
-- from public.order_items oi join public.orders o using (order_id)
-- where o.status = 'completed';
--
-- -- Tồn kho thấp (stock_quantity <= reorder_level)
-- select sku, name, stock_quantity, reorder_level from public.products
-- where is_active and stock_quantity <= reorder_level order by sku;
--
-- -- Kiểm tra tồn kho khớp nhật ký (kỳ vọng 0 dòng)
-- select p.sku, p.stock_quantity, coalesce(sum(l.change_qty), 0) as ledger_sum
-- from public.products p left join public.inventory_logs l using (product_id)
-- group by p.sku, p.stock_quantity
-- having p.stock_quantity <> coalesce(sum(l.change_qty), 0);
--
-- -- Test RPC (chạy trên SQL Editor với role postgres)
-- select public.create_order(1, 1, '[{"product_id": 1, "quantity": 1}]'::jsonb);

commit;
