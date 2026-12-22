# Thư viện DAX — Bao_Cao.SemanticModel

> Sinh tự động từ `Bao_Cao.SemanticModel/definition/tables/_Measures.tmdl` bằng `tools/gen_dax_doc.py`.
> Mọi measure đều lọc `'Fact_Sales'[order_status] = "completed"` trừ khi ghi chú khác (đơn pending/cancelled không tính doanh thu).

Tổng: **39 measure** trong 5 thư mục hiển thị.

| Thư mục | Số measure | Dùng cho |
|---|---|---|
| 1. Doanh thu & Bán hàng | 9 | KPI trang 1 & 2 |
| 2. Tăng trưởng | 4 | Biểu đồ combo doanh thu/MoM trang 1 |
| 3. Sản phẩm & Tồn kho | 12 | Trang 2 — Top bán chạy, cảnh báo tồn |
| 4. Khách hàng & Nhân viên | 6 | Trang 3 — khách mới/quay lại, hiệu suất |
| 5. Phụ trợ UI | 8 | Card drill-through, tiêu đề động |

## 1. Doanh thu & Bán hàng

### Total Revenue

Tổng doanh thu đơn completed = SUM(quantity × unit_price). Kiểm đối SQL: 19.210.000 ₫.

```dax
CALCULATE( SUM('Fact_Sales'[revenue]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0 "₫"`

### Revenue All Statuses

Doanh thu mọi trạng thái (gồm pending/cancelled) — chỉ dùng đối chiếu.

```dax
SUM('Fact_Sales'[revenue])
```

- Format: `#,##0 "₫"`

### Revenue Completed %

```dax
DIVIDE( [Total Revenue], [Revenue All Statuses] )
```

- Format: `0.0%`

### Total Orders

Số đơn completed (DISTINCTCOUNT order_id). Kỳ vọng 21.

```dax
CALCULATE( DISTINCTCOUNT('Fact_Sales'[order_id]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0`

### Orders All Statuses

```dax
DISTINCTCOUNT('Fact_Sales'[order_id])
```

- Format: `#,##0`

### Total Quantity

Tổng số lượng sản phẩm đã bán (đơn completed). Kỳ vọng 54.

```dax
CALCULATE( SUM('Fact_Sales'[quantity]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0`

### Avg Order Value

Giá trị trung bình mỗi đơn = Total Revenue / Total Orders. Kỳ vọng ~914.762 ₫.

```dax
DIVIDE( [Total Revenue], [Total Orders] )
```

- Format: `#,##0 "₫"`

### Total Customers

Số khách hàng khác nhau đã mua (đơn completed). Kỳ vọng 8.

```dax
CALCULATE( DISTINCTCOUNT('Fact_Sales'[customer_id]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0`

### Revenue per Customer

```dax
DIVIDE( [Total Revenue], [Total Customers] )
```

- Format: `#,##0 "₫"`

## 2. Tăng trưởng

### MoM Growth %

Tăng trưởng doanh thu tháng gần nhất trong ngữ cảnh so với tháng liền trước. Kỳ vọng toàn kỳ = -43,7% (T6 1,88 Tr vs T5 3,34 Tr); tháng 2 = +5,9%.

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

- Format: `+0.0%;-0.0%;0.0%`

### MoM Growth Amount

Chênh lệch doanh thu (VND) tháng gần nhất so với tháng liền trước.

```dax
VAR maxDate = MAX('Dim_Date'[Date])
VAR curStart = DATE(YEAR(maxDate), MONTH(maxDate), 1)
VAR curEnd = EOMONTH(maxDate, 0)
VAR prevStart = EOMONTH(maxDate, -2) + 1
VAR prevEnd = EOMONTH(maxDate, -1)
VAR curRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= curStart, 'Dim_Date'[Date] <= curEnd )
VAR prevRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= prevStart, 'Dim_Date'[Date] <= prevEnd )
RETURN curRev - prevRev
```

- Format: `+#,##0 "₫";-#,##0 "₫";0 "₫"`

### Running Revenue

Doanh thu luỹ kế (cumulative) theo ngày trong khoảng đang chọn.

```dax
CALCULATE( [Total Revenue], FILTER( ALLSELECTED('Dim_Date'[Date]), 'Dim_Date'[Date] <= MAX('Dim_Date'[Date]) ) )
```

- Format: `#,##0 "₫"`

### Revenue YTD

Doanh thu luỹ kế từ đầu năm tới ngày đang xét (Time Intelligence TOTALYTD).

```dax
TOTALYTD( [Total Revenue], 'Dim_Date'[Date] )
```

- Format: `#,##0 "₫"`

## 3. Sản phẩm & Tồn kho

### Products Sold

Số sản phẩm có phát sinh bán (đơn completed).

```dax
CALCULATE( DISTINCTCOUNT('Fact_Sales'[product_id]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0`

### Units Sold

```dax
CALCULATE( SUM('Fact_Sales'[quantity]), 'Fact_Sales'[order_status] = "completed" )
```

- Format: `#,##0`

### Top Product Rank

Xếp hạng sản phẩm theo doanh thu trong ngữ cảnh đang lọc; BLANK ở cấp tổng.

```dax
IF( ISINSCOPE('Dim_Products'[product_name]),
    RANKX( ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], , DESC, DENSE ),
    BLANK() )
```

- Format: `#,##0`

### Revenue Share %

```dax
DIVIDE( [Total Revenue], CALCULATE( [Total Revenue], ALLSELECTED() ) )
```

- Format: `0.0%`

### Top 5 Products Revenue

Doanh thu của Top 5 sản phẩm bán chạy trong ngữ cảnh hiện tại.

```dax
CALCULATE(
    [Total Revenue],
    TOPN( 5, ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], DESC )
)
```

- Format: `#,##0 "₫"`

### Top 5 Concentration %

```dax
DIVIDE( [Top 5 Products Revenue], [Total Revenue] )
```

- Format: `0.0%`

### Total Inventory Value

Giá trị tồn kho hiện tại = SUM(stock_quantity × unit_price), sản phẩm đang kinh doanh. Kỳ vọng 361.880.000 ₫.

```dax
CALCULATE( SUM('Fact_Inventory'[inventory_value]), 'Fact_Inventory'[is_active] = TRUE() )
```

- Format: `#,##0 "₫"`

### Total Stock

```dax
CALCULATE( SUM('Fact_Inventory'[stock_quantity]), 'Fact_Inventory'[is_active] = TRUE() )
```

- Format: `#,##0`

### Low Stock Count

Số SKU đang bán có stock_quantity <= reorder_level. Kỳ vọng 3 (GD002, GD001, PK002).

```dax
CALCULATE( SUM('Fact_Inventory'[is_low_stock]), 'Fact_Inventory'[is_active] = TRUE() )
```

- Format: `#,##0`

### Low Stock Value

```dax
CALCULATE( SUM('Fact_Inventory'[inventory_value]), 'Fact_Inventory'[is_low_stock] = 1, 'Fact_Inventory'[is_active] = TRUE() )
```

- Format: `#,##0 "₫"`

### Stock Status

```dax
VAR qty = SUM('Fact_Inventory'[stock_quantity])
VAR reorder = MAX('Fact_Inventory'[reorder_level])
RETURN
    SWITCH(
        TRUE(),
        qty <= 0, "Hết hàng",
        qty <= reorder, "Tồn thấp",
        "Đủ hàng"
    )
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Stock Status Color

```dax
SWITCH( [Stock Status], "Hết hàng", "#B91C1C", "Tồn thấp", "#B45309", "#15803D" )
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

## 4. Khách hàng & Nhân viên

### New Customers

Khách hàng có đơn completed đầu tiên rơi trong khoảng thời gian đang chọn (toàn kỳ 01–06/2025: 8; từng tháng: T1=4, T2=2, T3=2, T4–T6=0). Dùng ALLSELECTED để giữ bộ lọc ngoài visual (thành phố) — nếu dùng ALL thì khi lọc 1 thành phố sẽ đếm cả khách thành phố khác (Returning Customers âm).

```dax
VAR minMonth = MIN('Dim_Date'[Date])
VAR maxMonth = MAX('Dim_Date'[Date])
RETURN
    CALCULATE(
        DISTINCTCOUNT('Fact_Sales'[customer_id]),
        FILTER(
            ALLSELECTED('Dim_Customers'),
            'Dim_Customers'[first_order_date] >= minMonth
                && 'Dim_Customers'[first_order_date] <= maxMonth
        ),
        'Fact_Sales'[order_status] = "completed"
    )
```

- Format: `#,##0`

### Returning Customers

Khách đã mua trước kỳ đang xét và quay lại mua trong kỳ (từng tháng: T1=0, T2=2, T3=2, T4=4, T5=3, T6=2).

```dax
[Total Customers] - [New Customers]
```

- Format: `#,##0`

### Repeat Customers

Số khách hàng có từ 2 đơn completed trở lên trong ngữ cảnh đang lọc.

```dax
COUNTROWS(
    FILTER(
        VALUES('Dim_Customers'[customer_name]),
        [Total Orders] >= 2
    )
)
```

- Format: `#,##0`

### Repeat Rate %

```dax
DIVIDE( [Repeat Customers], [Total Customers] )
```

- Format: `0.0%`

### New Customer %

```dax
DIVIDE( [New Customers], [Total Customers] )
```

- Format: `0.0%`

### Orders per Customer

```dax
DIVIDE( [Total Orders], [Total Customers] )
```

- Format: `0.00`

## 5. Phụ trợ UI

### Selected Month

```dax
SELECTEDVALUE('Dim_Date'[YearMonth], "Tất cả các tháng")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected City

```dax
SELECTEDVALUE('Dim_Customers'[city], "Tất cả thành phố")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected Product

```dax
SELECTEDVALUE('Dim_Products'[product_name], "Tất cả sản phẩm")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected Customer Name

```dax
SELECTEDVALUE('Dim_Customers'[customer_name], "Chưa chọn khách hàng")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected Customer City

```dax
SELECTEDVALUE('Dim_Customers'[city], "—")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected Customer Phone

```dax
SELECTEDVALUE('Dim_Customers'[phone], "—")
```

- Format: `General` (measure văn bản — TMDL không có dòng formatString)

### Selected Customer Revenue

Doanh thu của khách hàng đang chọn ở trang drill-through.

```dax
[Total Revenue]
```

- Format: `#,##0 "₫"`

### Selected Customer Orders

```dax
[Total Orders]
```

- Format: `#,##0`

## Quy ước đặt tên & kiểm đối số liệu

- Tên measure tiếng Anh không dấu (an toàn khi gọi trong DAX, Q&A và URL API); mô tả tiếng Việt trong `///` (hiển thị trong Data pane và tooltip).
- `Total Revenue` = `SUM(Fact_Sales[revenue])` với `order_status = "completed"` → khớp truy vấn kiểm đối SQL:

```sql
SELECT SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM order_items oi JOIN orders o USING (order_id)
WHERE o.status = 'completed';   -- 19.210.000 ₫
```

- Các con số kỳ vọng trên dữ liệu mẫu (24 đơn, 47 dòng hàng) xem `evidence/DAX_KiemDoi.png` và `evidence/data.json`.
