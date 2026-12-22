# CLAUDE.md

Hướng dẫn cho Claude Code khi làm việc trong repo này.

## Dự án

Bài tập lớn cuối kỳ môn MIS: CSDL bán hàng thời trang **"MIS Store"** trên Supabase (7 bảng, 3NF), web app nhập liệu React ghi trực tiếp vào Supabase, ERD, và báo cáo Power BI (PBIP) kèm kịch bản demo Q&A/AI agent. Yêu cầu chấm điểm: [docs/yeu-cau-bai-tap-lon-cuoi-ky-nhom.md](docs/yeu-cau-bai-tap-lon-cuoi-ky-nhom.md). Kế hoạch chi tiết: [docs/ke-hoach-trien-khai-chi-tiet.md](docs/ke-hoach-trien-khai-chi-tiet.md). Tổng quan cho người dùng mới: [README.md](README.md).

Ngôn ngữ của dự án là **tiếng Việt** — viết comment, tài liệu, thông báo lỗi UI bằng tiếng Việt.

## Cấu trúc

| Đường dẫn | Vai trò |
|---|---|
| [README.md](README.md) | Hướng dẫn chạy + sử dụng chi tiết cho người non-tech (đi từ số 0 tới nộp bài). |
| [database/](database/) | [supabase_schema_and_seed.sql](database/supabase_schema_and_seed.sql) (DDL + comment metadata + index + seed 24 đơn + view `v_order_summary` + RPC `create_order`, `create_product` + RLS/policy; idempotent) và `erd_diagram.mmd` / `.png` / `.svg` (nguồn ERD Mermaid + ảnh xuất). |
| [webapp/](webapp/) | Mã nguồn React 19 + Vite + Tailwind + shadcn/ui. `src/App.tsx` chứa 4 tab (Tạo đơn hàng, Khách hàng, Sản phẩm, Đơn gần đây) + validation; `src/lib/supabase.ts` chứa kiểu dữ liệu, `buildClient`, `describeError`. |
| [index.html](index.html) | **File build artifact** (~1.6 MB, đã inline JS+CSS) — không sửa tay; mở trực tiếp bằng trình duyệt để demo. Sinh lại từ `webapp/` bằng `pnpm run build:index`. Không bao giờ `Read` toàn bộ file này. |
| [docs/](docs/) | Tài liệu: [HUONG_DAN_THUC_HANH.md](docs/HUONG_DAN_THUC_HANH.md) (thực hành Phase 5), `ke-hoach-trien-khai-chi-tiet.md`, `ke-hoach-trien-khai.md`, `yeu-cau-bai-tap-lon-cuoi-ky-nhom.md`. |
| [powerbi/](powerbi/) | Dự án Power BI dạng PBIP (TMDL + PBIR JSON): 7 bảng star schema, 39 measure, 4 trang. Chi tiết xem [powerbi/README.md](powerbi/README.md) và [powerbi/DAX_Library.md](powerbi/DAX_Library.md). |
| [powerbi/tools/](powerbi/tools/) | Generator/validator Python tất định: `gen_model.py`, `gen_report.py`, `gen_dax_doc.py`, `validate_pbip.py`, `extract_data.py`, `render_evidence.py`. |
| [powerbi/evidence/](powerbi/evidence/) | Ảnh PNG minh họa + `data.json` số liệu kiểm đối DAX↔SQL. |
| [nop-bai/](nop-bai/) | Thư mục trống để gom bài nộp cuối kỳ (báo cáo Word, slide, `.pbix`, ảnh chụp) — xem README mục "Nộp bài". |

Repo **không có git** — không chạy `git` commands.

## Quy tắc quan trọng

### Ảnh: KHÔNG tự ý đọc file ảnh

**Tuyệt đối không dùng Read (hay bất kỳ công cụ nào) để đọc/ mở file ảnh** (`*.png`, `*.jpg`, `*.jpeg`, `*.gif`, `*.webp`, `*.bmp`...) trong repo — ví dụ `database/erd_diagram.png` (1.8 MB), `powerbi/evidence/*.png`. Việc đọc ảnh sẽ **gây timeout** làm treo phiên làm việc.

- **Ngoại lệ duy nhất:** ảnh mà **chính user tự đính kèm** vào tin nhắn trong cuộc hội thoại này.
- Cần biết nội dung ảnh? Đọc nguồn tạo ra nó thay thế: `database/erd_diagram.mmd` cho ERD, `powerbi/tools/render_evidence.py` / `gen_report.py` cho ảnh evidence, `data.json` cho số liệu.
- `database/erd_diagram.svg` là text nên có thể đọc bằng grep/head nếu thật sự cần, nhưng ưu tiên đọc `.mmd`.

### Môi trường Node/Python

- Node mặc định trong shell là **v12** (quá cũ cho Vite 8). Trước khi chạy `pnpm`/`npm` trong `webapp/`:
  ```bash
  export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 22
  ```
- Python dùng `python3` (pyenv). Tool Power BI chỉ cần thư viện chuẩn + vài gói có sẵn (`jsonschema` cho `validate_pbip.py`).

### Không hardcode bí mật

- Web app không lưu credential trong mã: user tự nhập Project URL + anon key trên UI, lưu ở `localStorage` (`mis-store-supabase-config`).
- `powerbi/tools/extract_data.py` đọc `DATABASE_URL` từ biến môi trường hoặc dùng docker container local `btl-pg` (`BTL_PG_CONTAINER`). Không ghi connection string / mật khẩu / `.env` vào file trong repo.

### Sửa Power BI qua generator, không sửa tay

Các file `.tmdl` và `visual.json`/`page.json` trong `powerbi/Bao_Cao.SemanticModel` và `powerbi/Bao_Cao.Report` được sinh bởi `powerbi/tools/gen_model.py` và `gen_report.py`. Muốn đổi model/báo cáo thì sửa generator rồi chạy lại:

```bash
python3 powerbi/tools/gen_model.py
python3 powerbi/tools/gen_report.py
python3 powerbi/tools/gen_dax_doc.py     # nếu đổi measure
python3 powerbi/tools/validate_pbip.py   # bắt buộc chạy sau khi sinh
```

`validate_pbip.py` phải pass (schema JSON Microsoft + tham chiếu chéo TMDL) trước khi coi là xong. Không sửa trực tiếp output sinh ra vì lần generate sau sẽ ghi đè.

### CSDL & hợp đồng webapp ↔ Supabase

- Tên bảng/cột/RPC trong `App.tsx`, `supabase.ts`, `erd_diagram.mmd`, generator Power BI phải khớp 100% với DDL trong `database/supabase_schema_and_seed.sql`. Đổi schema thì cập nhật đồng bộ cả 4 nơi + seed + comment metadata.
- `orders` **không có** cột `total_amount` (cố ý, để giữ 3NF) — doanh thu tính từ `order_items.quantity * unit_price`. Không thêm lại cột dẫn xuất này.
- Ghi đơn hàng/sản phẩm phải đi qua RPC `create_order` / `create_product` (atomic: kiểm tồn kho `FOR UPDATE`, trừ kho, ghi `inventory_logs`); không INSERT thẳng vào `orders`/`order_items`/`products` từ web app.
- `stock_quantity` của `products` phải luôn khớp tổng `inventory_logs.change_qty` theo sản phẩm; RLS bật cho cả 7 bảng, anon chỉ SELECT (trừ `customers` được INSERT trực tiếp) + EXECUTE 2 RPC.
- Quy ước: PK `bigint GENERATED ALWAYS AS IDENTITY`, tiền `numeric(12,2)`, thời gian `timestamptz`, chuỗi `text`. Số liệu kiểm đối kỳ vọng (doanh thu 19.210.000 ₫, 21 đơn completed...) ghi trong `powerbi/README.md` mục 6 — nếu đổi seed thì cập nhật lại các số này và `evidence/data.json`.

### Kiểm tra trước khi báo hoàn thành

- Sửa `webapp/src/**` → chạy `pnpm run lint` (oxlint) và `pnpm run build:index` (tsc + vite + inline → ghi `../index.html`).
- Sửa `powerbi/tools/**` → chạy lại generator + `validate_pbip.py`.
- Sửa SQL → đảm bảo file vẫn idempotent (chạy 2 lần không lỗi) và giữ đúng thứ tự DROP/CREATE theo khóa ngoại.
- Đổi schema/measure/visual → rà lại `docs/HUONG_DAN_THUC_HANH.md` (tên bảng/cột/measure, số liệu kỳ vọng, danh sách visual từng trang) cho khớp.
- Không có test tự động nào khác; kiểm chứng thực tế nằm ở `powerbi/evidence/data.json` và `validate_pbip.py`.
