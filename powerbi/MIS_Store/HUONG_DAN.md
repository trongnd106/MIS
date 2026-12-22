# MIS Store – báo cáo Power BI

- `../../nop-bai/MIS_Store.pbix`: file để mở, trình bày và nộp.
- `MIS_Store.pbip` + 2 folder đi kèm: bản dự án dạng text.

## Các trang

| Trang | Nội dung |
|---|---|
| D1 Tổng quan | Doanh thu, số đơn, giá trị TB mỗi đơn, tăng trưởng tháng, danh mục, thành phố, trạng thái đơn, Top 5 |
| D2 Sản phẩm và tồn kho | Top 10 sản phẩm, số lượng theo danh mục, tồn kho, hàng cần nhập thêm |
| D3 Khách hàng và nhân viên | Khách mới/quay lại, danh sách khách, hiệu suất nhân viên |
| D3 Chi tiết khách hàng (ẩn) | Ở trang D3, chuột phải một khách → Drill through |

Trong Power BI Desktop, giữ **Ctrl** khi bấm các nút chuyển trang và "Đặt lại bộ lọc".

## Kết nối Supabase

Báo cáo đang đọc Supabase của nhóm. Mật khẩu không nằm trong repo, hỏi trong nhóm.

1. Cài chứng chỉ (mỗi máy một lần): Supabase → Database Settings → SSL Configuration → Download certificate.
   Cài vào **Current User → Trusted Root Certification Authorities**, không để Windows tự chọn kho.
2. Mở file, bấm **Refresh**. Khi được hỏi đăng nhập, chọn tab **Database**: user `postgres.<mã-project>`, mật khẩu là Database password.

Muốn đổi nguồn: **Transform data → Edit parameters**. `NguonDuLieu` = `Mau` dùng dữ liệu mẫu nhúng sẵn (không cần mạng),
`Supabase` dùng CSDL thật. Đổi project thì sửa `Server` theo **Connect → Session pooler**.

| Lỗi | Cách xử lý |
|---|---|
| `remote certificate is invalid` | Chưa cài chứng chỉ hoặc cài sai kho; làm lại bước 1 rồi mở lại Power BI |
| `[SCRAM] ... server nonce ...` | Bấm Refresh lại vài lần |

Nhập đơn mới trên web rồi bấm **Refresh** thì báo cáo cập nhật theo.

## Số liệu đối chiếu (dữ liệu mẫu)

Doanh thu 19.210.000 ₫ · 21 đơn hoàn thành / 24 đơn · 54 sản phẩm bán ra · TB 914.762 ₫/đơn · 8 khách ·
tồn kho 361.880.000 ₫ · 3 mã sắp hết · tháng 6 giảm 43,7% so với tháng 5 · Top 5 chiếm 53,7%.
