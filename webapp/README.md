# MIS Store — mã nguồn web nhập liệu (React + Vite)

Ứng dụng React 19 + Vite + Tailwind + shadcn/ui, ghi dữ liệu trực tiếp vào Supabase qua `@supabase/supabase-js`.

> **Người dùng không cần thư mục này** để demo. Chỉ mở file [`../index.html`](../index.html) (bản đã build sẵn) bằng trình duyệt — xem hướng dẫn ở [`../README.md`](../README.md) và [`../docs/HUONG_DAN_THUC_HANH.md`](../docs/HUONG_DAN_THUC_HANH.md) mục 3.

## Cấu trúc

| File | Vai trò |
|---|---|
| `src/App.tsx` | Toàn bộ giao diện 4 tab (Tạo đơn hàng, Khách hàng, Sản phẩm, Đơn gần đây) + validation |
| `src/lib/supabase.ts` | Kiểu dữ liệu, `buildClient`, `describeError`, `loadConfig/saveConfig` (localStorage) |
| `src/components/ui/*` | Component shadcn/ui |
| `scripts/inline.mjs` | Gom `dist/` thành 1 file HTML duy nhất → ghi đè `../index.html` |
| `index.html` | Template Vite (không phải bản demo) |

## Chạy dev

```bash
export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 22
cd webapp
pnpm install
pnpm dev
```

## Build lại `../index.html` sau khi sửa mã

```bash
export NVM_DIR="$HOME/.nvm" && source "$NVM_DIR/nvm.sh" && nvm use 22
cd webapp
pnpm run lint            # oxlint
pnpm run build:index     # tsc + vite build → dist/ → inline → ghi ../index.html
```

Chỉ gồm 2 bước: `pnpm run build` (Vite) rồi `node scripts/inline.mjs`. Script inline nhúng toàn bộ JS + CSS vào 1 file HTML, bỏ thẻ `<link rel="icon">` để file tự chứa, và ghi ra thư mục gốc dự án.
