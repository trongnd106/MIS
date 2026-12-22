#!/usr/bin/env python3
"""
Sinh phần Semantic Model (TMDL) của Power BI Project `Bao_Cao.pbip`.

Mô hình Star Schema cho CSDL bán hàng MIS Store (7 bảng 3NF trên Supabase):

    Fact_Sales  (order_items ⋈ orders)      1 dòng = 1 dòng chi tiết đơn
      ├── Dim_Products   (products ⋈ categories)
      ├── Dim_Customers  (customers + first_order_date)
      ├── Dim_Employees  (employees)
      └── Dim_Date       (lịch MIN–MAX orders.order_date, sinh trong Power Query)
    Fact_Inventory (products)               1 dòng = 1 sản phẩm (tồn kho hiện tại)
      └── Dim_Products
    _Measures       — thư viện measure DAX

Mọi partition là `m` (Power Query) trỏ tới PostgreSQL của Supabase qua 2 tham số
`Server` / `Database` (expressions.tmdl). Đổi 2 tham số này rồi Refresh.

Chạy:  python3 powerbi/tools/gen_model.py
"""
from __future__ import annotations

import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # powerbi/
PROJECT = "Bao_Cao"
MODEL_DIR = os.path.join(ROOT, f"{PROJECT}.SemanticModel")
REPORT_DIR = os.path.join(ROOT, f"{PROJECT}.Report")
DEF = os.path.join(MODEL_DIR, "definition")

NS = uuid.UUID("8c296288-0592-853f-8c29-62880592853f")


def uid(name: str) -> str:
    """UUID tất định theo tên (chạy lại sinh cùng GUID → diff sạch)."""
    return str(uuid.uuid5(NS, name))


# Tham số kết nối mặc định — sửa trong Power BI Desktop hoặc ngay tại đây.
DEFAULT_SERVER = "aws-0-ap-southeast-1.pooler.supabase.com:5432"
DEFAULT_DATABASE = "postgres"


# ---------------------------------------------------------------------------
# Tiện ích ghi TMDL
# ---------------------------------------------------------------------------

def write(rel_path: str, content: str) -> None:
    path = os.path.join(DEF, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def tmdl_string(s: str) -> str:
    return '"' + s.replace('"', '""') + '"'


def format_indented_dax(expr: str) -> str:
    """DAX nhiều dòng trong TMDL: mỗi dòng thụt 3 tab."""
    lines = [ln.rstrip() for ln in expr.strip().splitlines()]
    return "\n".join("\t\t\t" + ln for ln in lines)


class Col:
    def __init__(self, name, dtype, source=None, hidden=False, fmt=None,
                 summarize=None, sort_by=None, description=None, is_key=False,
                 key=False, dax=None, data_category=None):
        self.name = name
        self.dtype = dtype          # string | int64 | double | dateTime | boolean
        self.source = source or name
        self.hidden = hidden
        self.fmt = fmt
        self.key = is_key
        self.summarize = summarize or ("none" if dtype in ("string", "dateTime", "boolean") else "sum")
        self.sort_by = sort_by
        self.description = description
        self.dax = dax              # cột tính toán (nếu có)
        self.data_category = data_category


class Measure:
    def __init__(self, name, expr, fmt=None, folder=None, description=None, hidden=False):
        self.name = name
        self.expr = expr
        self.fmt = fmt
        self.folder = folder
        self.description = description
        self.hidden = hidden


def _col_like_name(name: str) -> str:
    """Tên cột trong TMDL: bọc nháy đơn nếu chứa ký tự đặc biệt/khoảng trắng."""
    if any(ch in name for ch in ".=:' ") or name[0].isdigit():
        return "'" + name.replace("'", "''") + "'"
    return name


def col_tmdl(table: str, c: Col) -> str:
    out = []
    if c.description:
        out.append(f"\t/// {c.description}")
    if c.dax is not None:
        out.append(f"\tcolumn '{c.name}' = {c.dax}")
    else:
        out.append(f"\tcolumn {_col_like_name(c.name)}")
    out.append(f"\t\tdataType: {c.dtype}")
    if c.key:
        out.append("\t\tisKey")
    if c.hidden:
        out.append("\t\tisHidden")
    if c.fmt:
        out.append(f"\t\tformatString: {c.fmt}")
    # lineageTag phải DUY NHẤT trong toàn model → khóa theo tên bảng + tên cột
    out.append(f"\t\tlineageTag: {uid(f'col:{table}.{c.name}')}")
    out.append(f"\t\tsummarizeBy: {c.summarize}")
    if c.dax is None:
        out.append(f"\t\tsourceColumn: {c.source}")
    if c.sort_by:
        out.append(f"\t\tsortByColumn: {_col_like_name(c.sort_by)}")
    if c.data_category:
        out.append(f"\t\tdataCategory: {c.data_category}")
    if c.dtype == "dateTime" and c.dax is None:
        out.append("")
        out.append("\t\tannotation UnderlyingDateTimeDataType = Date")
    return "\n".join(out)


def measure_tmdl(m: Measure) -> str:
    out = []
    if m.description:
        out.append(f"\t/// {m.description}")
    expr = m.expr.strip()
    if "\n" in expr:
        out.append(f"\tmeasure '{m.name}' =")
        out.append(format_indented_dax(expr))
    else:
        out.append(f"\tmeasure '{m.name}' = {expr}")
    # Power BI Desktop không ghi formatString cho measure văn bản (để trống = General);
    # chuỗi "General" không phải là format string hợp lệ trong TMDL → bỏ qua.
    if m.fmt and m.fmt != "General":
        out.append(f"\t\tformatString: {m.fmt}")
    if m.folder:
        out.append(f"\t\tdisplayFolder: {m.folder}")
    if m.hidden:
        out.append("\t\tisHidden")
    out.append(f"\t\tlineageTag: {uid('measure:' + m.name)}")
    return "\n".join(out)


def m_partition(table: str, m_code: str) -> str:
    lines = [f"\tpartition {table} = m", "\t\tmode: import", "\t\tsource ="]
    for ln in m_code.strip().splitlines():
        lines.append("\t\t\t\t" + ln.rstrip())
    lines.append("")
    lines.append("\tannotation PBI_ResultType = Table")
    return "\n".join(lines)


def table_tmdl(name: str, cols, measures=(), partition="", description=None,
               data_category=None) -> str:
    head = (f"/// {description}\n" if description else "") + f"table {name}\n"
    head += f"\tlineageTag: {uid('table:' + name)}\n"
    if data_category:
        head += f"\tdataCategory: {data_category}\n"
    blocks = [head.rstrip("\n")]
    blocks += [measure_tmdl(m) for m in measures]
    blocks += [col_tmdl(name, c) for c in cols]
    body = "\n\n".join(blocks)
    # partition đứng liền sau column cuối (đúng chuẩn Power BI ghi), rồi 1 dòng trống trước annotation
    part_lines = partition.rstrip("\n").split("\n")
    body += "\n" + "\n".join(part_lines) + "\n"
    return body


# ---------------------------------------------------------------------------
# Power Query M — nguồn PostgreSQL Supabase (2 tham số Server, Database)
# ---------------------------------------------------------------------------

PQ_DIM_DATE = r'''let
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
    addYearQuarter = Table.AddColumn(addQuarter, "YearQuarter", each Text.From(Date.Year([Date])) & "-Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    addYearMonth = Table.AddColumn(addYearQuarter, "YearMonth", each Date.ToText([Date], [Format = "yyyy-MM"]), type text),
    addMonthNo = Table.AddColumn(addYearMonth, "MonthNo", each Date.Month([Date]), Int64.Type),
    addMonthYear = Table.AddColumn(addMonthNo, "MonthYear", each Date.ToText([Date], [Format = "MM/yyyy"]), type text),
    addMonthName = Table.AddColumn(addMonthYear, "MonthName", each "Tháng " & Text.From(Date.Month([Date])), type text),
    addYearMonthNo = Table.AddColumn(addMonthName, "YearMonthNo", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    addDayOfWeek = Table.AddColumn(addYearMonthNo, "DayOfWeek", each {"Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"}{Date.DayOfWeek([Date], Day.Monday)}, type text),
    removed = Table.SelectColumns(addDayOfWeek, {"Date", "Year", "Quarter", "YearQuarter", "YearMonth", "YearMonthNo", "MonthNo", "MonthName", "MonthYear", "DayOfWeek"})
in
    removed'''

PQ_DIM_PRODUCTS = r'''let
    Source = PostgreSQL.Database(Server, Database),
    products = Source{[Schema = "public", Item = "products"]}[Data],
    categories = Source{[Schema = "public", Item = "categories"]}[Data],
    #"Merged categories" = Table.NestedJoin(products, {"category_id"}, categories, {"category_id"}, "cat", JoinKind.LeftOuter),
    #"Expanded categories" = Table.ExpandTableColumn(#"Merged categories", "cat", {"name"}, {"category_name"}),
    #"Removed technical columns" = Table.RemoveColumns(#"Expanded categories", {"description", "created_at"}),
    #"Renamed columns" = Table.RenameColumns(#"Removed technical columns", {{"name", "product_name"}}),
    #"Added low stock flag" = Table.AddColumn(#"Renamed columns", "is_low_stock", each if [is_active] and [stock_quantity] <= [reorder_level] then 1 else 0, Int64.Type),
    #"Changed types" = Table.TransformColumnTypes(#"Added low stock flag", {{"product_id", Int64.Type}, {"category_id", Int64.Type}, {"sku", type text}, {"product_name", type text}, {"unit_price", Currency.Type}, {"stock_quantity", Int64.Type}, {"reorder_level", Int64.Type}, {"is_active", type logical}, {"category_name", type text}, {"is_low_stock", Int64.Type}}, "en-US")
in
    #"Changed types"'''

PQ_DIM_CUSTOMERS = r'''let
    Source = PostgreSQL.Database(Server, Database),
    customers = Source{[Schema = "public", Item = "customers"]}[Data],
    orders = Source{[Schema = "public", Item = "orders"]}[Data],
    #"Removed technical columns" = Table.RemoveColumns(customers, {"created_at"}),
    #"Selected order keys" = Table.TransformColumnTypes(Table.SelectColumns(orders, {"customer_id", "order_date"}), {{"customer_id", Int64.Type}, {"order_date", type datetimezone}}),
    #"First order per customer" = Table.Group(#"Selected order keys", {"customer_id"}, {{"first_order_date", each List.Min([order_date]), type datetimezone}}),
    #"First order date day" = Table.TransformColumnTypes(Table.AddColumn(#"First order per customer", "first_order_date_day", each Date.From(DateTimeZone.SwitchZone([first_order_date], 7)), type date), {{"first_order_date_day", type date}}),
    #"Merged first order" = Table.NestedJoin(#"Removed technical columns", {"customer_id"}, Table.SelectColumns(#"First order date day", {"customer_id", "first_order_date_day"}), {"customer_id"}, "first_order", JoinKind.LeftOuter),
    #"Expanded first order" = Table.ExpandTableColumn(#"Merged first order", "first_order", {"first_order_date_day"}),
    #"Renamed columns" = Table.RenameColumns(#"Expanded first order", {{"full_name", "customer_name"}, {"first_order_date_day", "first_order_date"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns", {{"customer_id", Int64.Type}, {"customer_name", type text}, {"phone", type text}, {"email", type text}, {"city", type text}, {"first_order_date", type date}}, "en-US")
in
    #"Changed types"'''

PQ_DIM_EMPLOYEES = r'''let
    Source = PostgreSQL.Database(Server, Database),
    employees = Source{[Schema = "public", Item = "employees"]}[Data],
    #"Removed columns" = Table.RemoveColumns(employees, {"email"}),
    #"Renamed columns" = Table.RenameColumns(#"Removed columns", {{"full_name", "employee_name"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns", {{"employee_id", Int64.Type}, {"employee_code", type text}, {"employee_name", type text}, {"role", type text}, {"phone", type text}, {"hired_at", type date}, {"is_active", type logical}}, "en-US")
in
    #"Changed types"'''

PQ_FACT_SALES = r'''let
    Source = PostgreSQL.Database(Server, Database),
    orders = Source{[Schema = "public", Item = "orders"]}[Data],
    items = Source{[Schema = "public", Item = "order_items"]}[Data],
    #"Merged orders" = Table.NestedJoin(items, {"order_id"}, orders, {"order_id"}, "ord", JoinKind.Inner),
    #"Expanded orders" = Table.ExpandTableColumn(#"Merged orders", "ord", {"order_code", "customer_id", "employee_id", "order_date", "status"}, {"order_code", "customer_id", "employee_id", "order_date", "status"}),
    #"Typed order timestamp" = Table.TransformColumnTypes(#"Expanded orders", {{"order_date", type datetimezone}}),
    #"Added order local date" = Table.AddColumn(#"Typed order timestamp", "order_local_date", each Date.From(DateTimeZone.SwitchZone([order_date], 7)), type date),
    #"Typed order local date" = Table.TransformColumnTypes(#"Added order local date", {{"order_local_date", type date}}),
    #"Added revenue" = Table.AddColumn(#"Typed order local date", "revenue", each [quantity] * [unit_price], Currency.Type),
    #"Added completed revenue" = Table.AddColumn(#"Added revenue", "completed_revenue", each if [status] = "completed" then [revenue] else 0, Currency.Type),
    #"Selected columns" = Table.SelectColumns(#"Added completed revenue", {"order_id", "order_code", "order_local_date", "order_date", "status", "customer_id", "employee_id", "product_id", "quantity", "unit_price", "revenue", "completed_revenue"}),
    #"Renamed columns" = Table.RenameColumns(#"Selected columns", {{"order_local_date", "order_day"}, {"order_date", "order_timestamp"}, {"status", "order_status"}}),
    #"Changed types" = Table.TransformColumnTypes(#"Renamed columns", {{"order_id", Int64.Type}, {"order_code", type text}, {"order_day", type date}, {"order_timestamp", type datetimezone}, {"order_status", type text}, {"customer_id", Int64.Type}, {"employee_id", Int64.Type}, {"product_id", Int64.Type}, {"quantity", Int64.Type}, {"unit_price", Currency.Type}, {"revenue", Currency.Type}, {"completed_revenue", Currency.Type}}, "en-US")
in
    #"Changed types"'''

PQ_FACT_INVENTORY = r'''let
    Source = PostgreSQL.Database(Server, Database),
    products = Source{[Schema = "public", Item = "products"]}[Data],
    #"Selected columns" = Table.SelectColumns(products, {"product_id", "stock_quantity", "reorder_level", "unit_price", "is_active"}),
    #"Added inventory value" = Table.AddColumn(#"Selected columns", "inventory_value", each [stock_quantity] * [unit_price], Currency.Type),
    #"Added low stock flag" = Table.AddColumn(#"Added inventory value", "is_low_stock", each if [is_active] and [stock_quantity] <= [reorder_level] then 1 else 0, Int64.Type),
    #"Changed types" = Table.TransformColumnTypes(#"Added low stock flag", {{"product_id", Int64.Type}, {"stock_quantity", Int64.Type}, {"reorder_level", Int64.Type}, {"unit_price", Currency.Type}, {"is_active", type logical}, {"inventory_value", Currency.Type}, {"is_low_stock", Int64.Type}}, "en-US")
in
    #"Changed types"'''


# ---------------------------------------------------------------------------
# Các bảng chiều (Dimensions)
# ---------------------------------------------------------------------------
DIM_DATE = table_tmdl(
    "Dim_Date",
    description="Bảng chiều thời gian (Date dimension) cho Time Intelligence: sinh trong Power Query "
                "(List.Dates) phủ đúng khoảng MIN–MAX orders.order_date (giờ VN, UTC+7); cột Date là isKey + dataCategory Time "
                "(đánh dấu Mark as date table).",
    data_category="Time",
    cols=[
        Col("Date", "dateTime", fmt="yyyy-mm-dd", is_key=True, summarize="none",
            description="Ngày (không giờ) dùng làm khóa liên kết với Fact_Sales[order_day]."),
        Col("Year", "int64", fmt="0", summarize="none"),
        Col("Quarter", "string", summarize="none"),
        Col("YearQuarter", "string", summarize="none"),
        Col("YearMonth", "string", sort_by="YearMonthNo",
            description="Nhãn YYYY-MM dùng cho trục thời gian; sắp theo YearMonthNo (số YYYYMM)."),
        Col("YearMonthNo", "int64", fmt="0", hidden=True, summarize="none",
            description="Khóa sắp xếp dạng số YYYYMM (Year×100 + Month) — cột sortByColumn hợp lệ cho YearMonth/MonthYear."),
        Col("MonthNo", "int64", fmt="0", hidden=True, summarize="none"),
        Col("MonthName", "string", sort_by="MonthNo"),
        Col("MonthYear", "string", sort_by="YearMonthNo"),
        Col("DayOfWeek", "string"),
    ],
    partition=m_partition("Dim_Date", PQ_DIM_DATE),
)

DIM_PRODUCTS = table_tmdl(
    "Dim_Products",
    description="Chiều sản phẩm: products gộp categories (2 bảng Supabase merge trong Power Query) — "
                "1 chiều phẳng, bỏ cột kỹ thuật description/created_at.",
    cols=[
        Col("product_id", "int64", hidden=True, fmt="0", summarize="none"),
        Col("category_id", "int64", hidden=True, fmt="0", summarize="none"),
        Col("sku", "string"),
        Col("product_name", "string"),
        Col("unit_price", "decimal", fmt="#,##0 \"₫\"", summarize="none",
            description="Giá niêm yết hiện tại (VND); giá đã chốt lúc bán nằm ở Fact_Sales[unit_price]."),
        Col("stock_quantity", "int64", fmt="#,##0", summarize="none"),
        Col("reorder_level", "int64", fmt="#,##0", summarize="none"),
        Col("is_active", "boolean"),
        Col("category_name", "string"),
        Col("is_low_stock", "int64", fmt="0", hidden=True, summarize="none",
            description="1 nếu sản phẩm đang bán và stock_quantity <= reorder_level (tạo trong Power Query)."),
    ],
    partition=m_partition("Dim_Products", PQ_DIM_PRODUCTS),
)

DIM_CUSTOMERS = table_tmdl(
    "Dim_Customers",
    description="Chiều khách hàng (customers) + first_order_date tính trong Power Query "
                "(MIN order_date mọi trạng thái, quy đổi về ngày giờ VN UTC+7) để phân loại khách mới / quay lại.",
    cols=[
        Col("customer_id", "int64", hidden=True, fmt="0", summarize="none"),
        Col("customer_name", "string"),
        Col("phone", "string"),
        Col("email", "string"),
        Col("city", "string"),
        Col("first_order_date", "dateTime", fmt="yyyy-mm-dd", hidden=True, summarize="none",
            description="Ngày đặt hàng đầu tiên — nguồn cho measure 'New Customers'."),
    ],
    partition=m_partition("Dim_Customers", PQ_DIM_CUSTOMERS),
)

DIM_EMPLOYEES = table_tmdl(
    "Dim_Employees",
    description="Chiều nhân viên (employees): bán hàng / quản lý cửa hàng / kho vận.",
    cols=[
        Col("employee_id", "int64", hidden=True, fmt="0", summarize="none"),
        Col("employee_code", "string"),
        Col("employee_name", "string"),
        Col("role", "string"),
        Col("phone", "string"),
        Col("hired_at", "dateTime", fmt="yyyy-mm-dd", hidden=True, summarize="none"),
        Col("is_active", "boolean"),
    ],
    partition=m_partition("Dim_Employees", PQ_DIM_EMPLOYEES),
)


# ---------------------------------------------------------------------------
# Bảng sự kiện (Facts)
# ---------------------------------------------------------------------------
FACT_SALES = table_tmdl(
    "Fact_Sales",
    description="Bảng sự kiện trung tâm: 1 dòng = 1 dòng chi tiết đơn (order_items ⋈ orders). "
                "Cột dẫn xuất revenue = quantity × unit_price tạo trong Power Query.",
    cols=[
        Col("order_id", "int64", fmt="0", hidden=True, summarize="none"),
        Col("order_code", "string"),
        Col("order_day", "dateTime", fmt="yyyy-mm-dd", summarize="none",
            description="Ngày đặt hàng theo giờ Việt Nam (UTC+7) — khóa nối Dim_Date[Date]."),
        Col("order_timestamp", "dateTime", fmt="yyyy-mm-dd hh:mm", hidden=True, summarize="none"),
        Col("order_status", "string",
            description="completed / pending / cancelled — measure doanh thu mặc định lọc completed."),
        Col("customer_id", "int64", fmt="0", hidden=True, summarize="none"),
        Col("employee_id", "int64", fmt="0", hidden=True, summarize="none"),
        Col("product_id", "int64", fmt="0", hidden=True, summarize="none"),
        Col("quantity", "int64", fmt="#,##0", summarize="sum"),
        Col("unit_price", "decimal", fmt="#,##0 \"₫\"", summarize="none",
            description="Giá bán chốt tại thời điểm giao dịch (cột lịch sử của order_items)."),
        Col("revenue", "decimal", fmt="#,##0 \"₫\"", summarize="sum",
            description="Doanh thu dòng = quantity × unit_price (cột dẫn xuất, Power Query)."),
        Col("completed_revenue", "decimal", fmt="#,##0 \"₫\"", hidden=True, summarize="sum",
            description="revenue nếu đơn completed, ngược lại 0 — cột phụ trợ cho bộ lọc TopN."),
    ],
    partition=m_partition("Fact_Sales", PQ_FACT_SALES),
)

FACT_INVENTORY = table_tmdl(
    "Fact_Inventory",
    description="Ảnh chụp tồn kho hiện tại (1 dòng = 1 sản phẩm, bảng products). "
                "Cột inventory_value và is_low_stock tạo trong Power Query.",
    cols=[
        Col("product_id", "int64", hidden=True, fmt="0", summarize="none"),
        Col("stock_quantity", "int64", fmt="#,##0", summarize="sum"),
        Col("reorder_level", "int64", fmt="#,##0", summarize="none"),
        Col("unit_price", "decimal", fmt="#,##0 \"₫\"", summarize="none"),
        Col("inventory_value", "decimal", fmt="#,##0 \"₫\"", summarize="sum"),
        Col("is_low_stock", "int64", fmt="0", summarize="sum"),
        Col("is_active", "boolean"),
    ],
    partition=m_partition("Fact_Inventory", PQ_FACT_INVENTORY),
)


# ---------------------------------------------------------------------------
# _Measures — thư viện DAX
# ---------------------------------------------------------------------------
DONE = "'Fact_Sales'[order_status] = \"completed\""

MEASURES = [
    # 1. Doanh thu & Bán hàng
    Measure("Total Revenue", f"CALCULATE( SUM('Fact_Sales'[revenue]), {DONE} )",
            fmt="#,##0 \"₫\"", folder="1. Doanh thu & Bán hàng",
            description="Tổng doanh thu đơn completed = SUM(quantity × unit_price). Kiểm đối SQL: 19.210.000 ₫."),
    Measure("Revenue All Statuses", "SUM('Fact_Sales'[revenue])",
            fmt="#,##0 \"₫\"", folder="1. Doanh thu & Bán hàng",
            description="Doanh thu mọi trạng thái (gồm pending/cancelled) — chỉ dùng đối chiếu."),
    Measure("Revenue Completed %", "DIVIDE( [Total Revenue], [Revenue All Statuses] )",
            fmt="0.0%", folder="1. Doanh thu & Bán hàng"),
    Measure("Total Orders", f"CALCULATE( DISTINCTCOUNT('Fact_Sales'[order_id]), {DONE} )",
            fmt="#,##0", folder="1. Doanh thu & Bán hàng",
            description="Số đơn completed (DISTINCTCOUNT order_id). Kỳ vọng 21."),
    Measure("Orders All Statuses", "DISTINCTCOUNT('Fact_Sales'[order_id])",
            fmt="#,##0", folder="1. Doanh thu & Bán hàng"),
    Measure("Total Quantity", f"CALCULATE( SUM('Fact_Sales'[quantity]), {DONE} )",
            fmt="#,##0", folder="1. Doanh thu & Bán hàng",
            description="Tổng số lượng sản phẩm đã bán (đơn completed). Kỳ vọng 54."),
    Measure("Avg Order Value", "DIVIDE( [Total Revenue], [Total Orders] )",
            fmt="#,##0 \"₫\"", folder="1. Doanh thu & Bán hàng",
            description="Giá trị trung bình mỗi đơn = Total Revenue / Total Orders. Kỳ vọng ~914.762 ₫."),
    Measure("Total Customers", f"CALCULATE( DISTINCTCOUNT('Fact_Sales'[customer_id]), {DONE} )",
            fmt="#,##0", folder="1. Doanh thu & Bán hàng",
            description="Số khách hàng khác nhau đã mua (đơn completed). Kỳ vọng 8."),
    Measure("Revenue per Customer", "DIVIDE( [Total Revenue], [Total Customers] )",
            fmt="#,##0 \"₫\"", folder="1. Doanh thu & Bán hàng"),

    # 2. Tăng trưởng — tính theo tháng dương lịch của ngày lớn nhất trong ngữ cảnh:
    #    đúng cho KPI tổng, KPI khi lọc 1 tháng và từng điểm trên biểu đồ tháng.
    Measure("MoM Growth %", """
VAR maxDate = MAX('Dim_Date'[Date])
VAR curStart = DATE(YEAR(maxDate), MONTH(maxDate), 1)
VAR curEnd = EOMONTH(maxDate, 0)
VAR prevStart = EOMONTH(maxDate, -2) + 1
VAR prevEnd = EOMONTH(maxDate, -1)
VAR curRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= curStart, 'Dim_Date'[Date] <= curEnd )
VAR prevRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= prevStart, 'Dim_Date'[Date] <= prevEnd )
RETURN DIVIDE( curRev - prevRev, prevRev )
""".strip(), fmt="+0.0%;-0.0%;0.0%", folder="2. Tăng trưởng",
            description="Tăng trưởng doanh thu tháng gần nhất trong ngữ cảnh so với tháng liền trước. "
                        "Kỳ vọng toàn kỳ = -43,7% (T6 1,88 Tr vs T5 3,34 Tr); tháng 2 = +5,9%."),
    Measure("MoM Growth Amount", """
VAR maxDate = MAX('Dim_Date'[Date])
VAR curStart = DATE(YEAR(maxDate), MONTH(maxDate), 1)
VAR curEnd = EOMONTH(maxDate, 0)
VAR prevStart = EOMONTH(maxDate, -2) + 1
VAR prevEnd = EOMONTH(maxDate, -1)
VAR curRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= curStart, 'Dim_Date'[Date] <= curEnd )
VAR prevRev = CALCULATE( [Total Revenue], REMOVEFILTERS('Dim_Date'), 'Dim_Date'[Date] >= prevStart, 'Dim_Date'[Date] <= prevEnd )
RETURN curRev - prevRev
""".strip(), fmt="+#,##0 \"₫\";-#,##0 \"₫\";0 \"₫\"", folder="2. Tăng trưởng",
            description="Chênh lệch doanh thu (VND) tháng gần nhất so với tháng liền trước."),
    Measure("Running Revenue",
            "CALCULATE( [Total Revenue], FILTER( ALLSELECTED('Dim_Date'[Date]), 'Dim_Date'[Date] <= MAX('Dim_Date'[Date]) ) )",
            fmt="#,##0 \"₫\"", folder="2. Tăng trưởng",
            description="Doanh thu luỹ kế (cumulative) theo ngày trong khoảng đang chọn."),
    Measure("Revenue YTD", "TOTALYTD( [Total Revenue], 'Dim_Date'[Date] )",
            fmt="#,##0 \"₫\"", folder="2. Tăng trưởng",
            description="Doanh thu luỹ kế từ đầu năm tới ngày đang xét (Time Intelligence TOTALYTD)."),

    # 3. Sản phẩm & Tồn kho
    Measure("Products Sold", f"CALCULATE( DISTINCTCOUNT('Fact_Sales'[product_id]), {DONE} )",
            fmt="#,##0", folder="3. Sản phẩm & Tồn kho",
            description="Số sản phẩm có phát sinh bán (đơn completed)."),
    Measure("Units Sold", f"CALCULATE( SUM('Fact_Sales'[quantity]), {DONE} )",
            fmt="#,##0", folder="3. Sản phẩm & Tồn kho"),
    Measure("Top Product Rank", """
IF( ISINSCOPE('Dim_Products'[product_name]),
    RANKX( ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], , DESC, DENSE ),
    BLANK() )
""".strip(), fmt="#,##0", folder="3. Sản phẩm & Tồn kho",
            description="Xếp hạng sản phẩm theo doanh thu trong ngữ cảnh đang lọc; BLANK ở cấp tổng."),
    Measure("Revenue Share %", "DIVIDE( [Total Revenue], CALCULATE( [Total Revenue], ALLSELECTED() ) )",
            fmt="0.0%", folder="3. Sản phẩm & Tồn kho"),
    Measure("Top 5 Products Revenue", """
CALCULATE(
    [Total Revenue],
    TOPN( 5, ALLSELECTED('Dim_Products'[product_name]), [Total Revenue], DESC )
)
""".strip(), fmt="#,##0 \"₫\"", folder="3. Sản phẩm & Tồn kho",
            description="Doanh thu của Top 5 sản phẩm bán chạy trong ngữ cảnh hiện tại."),
    Measure("Top 5 Concentration %", "DIVIDE( [Top 5 Products Revenue], [Total Revenue] )",
            fmt="0.0%", folder="3. Sản phẩm & Tồn kho"),
    Measure("Total Inventory Value", "CALCULATE( SUM('Fact_Inventory'[inventory_value]), 'Fact_Inventory'[is_active] = TRUE() )",
            fmt="#,##0 \"₫\"", folder="3. Sản phẩm & Tồn kho",
            description="Giá trị tồn kho hiện tại = SUM(stock_quantity × unit_price), sản phẩm đang kinh doanh. Kỳ vọng 361.880.000 ₫."),
    Measure("Total Stock", "CALCULATE( SUM('Fact_Inventory'[stock_quantity]), 'Fact_Inventory'[is_active] = TRUE() )",
            fmt="#,##0", folder="3. Sản phẩm & Tồn kho"),
    Measure("Low Stock Count", "CALCULATE( SUM('Fact_Inventory'[is_low_stock]), 'Fact_Inventory'[is_active] = TRUE() )",
            fmt="#,##0", folder="3. Sản phẩm & Tồn kho",
            description="Số SKU đang bán có stock_quantity <= reorder_level. Kỳ vọng 3 (GD002, GD001, PK002)."),
    Measure("Low Stock Value", "CALCULATE( SUM('Fact_Inventory'[inventory_value]), 'Fact_Inventory'[is_low_stock] = 1, 'Fact_Inventory'[is_active] = TRUE() )",
            fmt="#,##0 \"₫\"", folder="3. Sản phẩm & Tồn kho"),
    Measure("Stock Status", """
VAR qty = SUM('Fact_Inventory'[stock_quantity])
VAR reorder = MAX('Fact_Inventory'[reorder_level])
RETURN
    SWITCH(
        TRUE(),
        qty <= 0, "Hết hàng",
        qty <= reorder, "Tồn thấp",
        "Đủ hàng"
    )
""".strip(), fmt="General", folder="3. Sản phẩm & Tồn kho"),
    Measure("Stock Status Color", 'SWITCH( [Stock Status], "Hết hàng", "#B91C1C", "Tồn thấp", "#B45309", "#15803D" )',
            fmt="General", folder="3. Sản phẩm & Tồn kho", hidden=True),

    # 4. Khách hàng & Nhân viên
    Measure("New Customers", """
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
""".strip(), fmt="#,##0", folder="4. Khách hàng & Nhân viên",
            description="Khách hàng có đơn completed đầu tiên rơi trong khoảng thời gian đang chọn "
                        "(toàn kỳ 01–06/2025: 8; từng tháng: T1=4, T2=2, T3=2, T4–T6=0). "
                        "Dùng ALLSELECTED để giữ bộ lọc ngoài visual (thành phố) — nếu dùng ALL thì "
                        "khi lọc 1 thành phố sẽ đếm cả khách thành phố khác (Returning Customers âm)."),
    Measure("Returning Customers", "[Total Customers] - [New Customers]",
            fmt="#,##0", folder="4. Khách hàng & Nhân viên",
            description="Khách đã mua trước kỳ đang xét và quay lại mua trong kỳ "
                        "(từng tháng: T1=0, T2=2, T3=2, T4=4, T5=3, T6=2)."),
    Measure("Repeat Customers", """
COUNTROWS(
    FILTER(
        VALUES('Dim_Customers'[customer_name]),
        [Total Orders] >= 2
    )
)
""".strip(), fmt="#,##0", folder="4. Khách hàng & Nhân viên",
            description="Số khách hàng có từ 2 đơn completed trở lên trong ngữ cảnh đang lọc."),
    Measure("Repeat Rate %", "DIVIDE( [Repeat Customers], [Total Customers] )",
            fmt="0.0%", folder="4. Khách hàng & Nhân viên"),
    Measure("New Customer %", "DIVIDE( [New Customers], [Total Customers] )",
            fmt="0.0%", folder="4. Khách hàng & Nhân viên"),
    Measure("Orders per Customer", "DIVIDE( [Total Orders], [Total Customers] )",
            fmt="0.00", folder="4. Khách hàng & Nhân viên"),

    # 5. Phụ trợ UI
    Measure("Selected Month", 'SELECTEDVALUE(\'Dim_Date\'[YearMonth], "Tất cả các tháng")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected City", 'SELECTEDVALUE(\'Dim_Customers\'[city], "Tất cả thành phố")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected Product", 'SELECTEDVALUE(\'Dim_Products\'[product_name], "Tất cả sản phẩm")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected Customer Name", 'SELECTEDVALUE(\'Dim_Customers\'[customer_name], "Chưa chọn khách hàng")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected Customer City", 'SELECTEDVALUE(\'Dim_Customers\'[city], "—")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected Customer Phone", 'SELECTEDVALUE(\'Dim_Customers\'[phone], "—")',
            fmt="General", folder="5. Phụ trợ UI"),
    Measure("Selected Customer Revenue", "[Total Revenue]",
            fmt="#,##0 \"₫\"", folder="5. Phụ trợ UI",
            description="Doanh thu của khách hàng đang chọn ở trang drill-through."),
    Measure("Selected Customer Orders", "[Total Orders]",
            fmt="#,##0", folder="5. Phụ trợ UI"),
]

MEASURES_TABLE = table_tmdl(
    "_Measures",
    description="Bảng chứa toàn bộ measure DAX (bảng rỗng 1 cột kỹ thuật ẩn).",
    measures=MEASURES,
    cols=[Col("Column", "string", hidden=True)],
    partition=(
        "\tpartition _Measures = m\n"
        "\t\tmode: import\n"
        "\t\tsource =\n"
        "\t\t\t\tlet\n"
        "\t\t\t\t    Source = #table(type table [Column = text], {})\n"
        "\t\t\t\tin\n"
        "\t\t\t\t    Source\n"
    ),
)


# ---------------------------------------------------------------------------
# Quan hệ — star schema, 1 chiều từ dimension → fact
# ---------------------------------------------------------------------------
RELATIONSHIPS = [
    ("Fact_Sales.customer_id", "Dim_Customers.customer_id", "rel_fact_customers"),
    ("Fact_Sales.employee_id", "Dim_Employees.employee_id", "rel_fact_employees"),
    ("Fact_Sales.product_id", "Dim_Products.product_id", "rel_fact_products"),
    ("Fact_Sales.order_day", "Dim_Date.Date", "rel_fact_date"),
    ("Fact_Inventory.product_id", "Dim_Products.product_id", "rel_inventory_products"),
]


def relationships_tmdl() -> str:
    return "\n".join(
        f"relationship {uid(key)}\n\tfromColumn: {frm}\n\ttoColumn: {to}\n"
        for frm, to, key in RELATIONSHIPS
    )


def expressions_tmdl() -> str:
    return (
        "/// PostgreSQL endpoint của Supabase — dùng Supavisor/Session pooler để có IPv4 cho Power BI Desktop.\n"
        "/// Dạng: aws-0-<region>.pooler.supabase.com:5432 (Supabase → Connect → Session pooler).\n"
        f"expression Server = {tmdl_string(DEFAULT_SERVER)} meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
        f"\tlineageTag: {uid('expr:Server')}\n\n"
        "\tannotation PBI_ResultType = Text\n\n"
        "/// Tên database PostgreSQL của Supabase (mặc định 'postgres').\n"
        f"expression Database = {tmdl_string(DEFAULT_DATABASE)} meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
        f"\tlineageTag: {uid('expr:Database')}\n\n"
        "\tannotation PBI_ResultType = Text\n"
    )


TABLES = [
    ("Dim_Date", DIM_DATE),
    ("Dim_Products", DIM_PRODUCTS),
    ("Dim_Customers", DIM_CUSTOMERS),
    ("Dim_Employees", DIM_EMPLOYEES),
    ("Fact_Sales", FACT_SALES),
    ("Fact_Inventory", FACT_INVENTORY),
    ("_Measures", MEASURES_TABLE),
]


def model_tmdl() -> str:
    query_order = json.dumps(["Server", "Database"] + [t[0] for t in TABLES])
    refs = "\n".join(f"ref table {t[0]}" for t in TABLES)
    return (
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 1\n\n"
        f"annotation PBI_QueryOrder = {query_order}\n\n"
        "annotation PBI_ProTooling = [\"DevMode\"]\n\n"
        f"{refs}\n\n"
        "ref cultureInfo en-US\n"
    )


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def build_model() -> None:
    os.makedirs(DEF, exist_ok=True)
    write("database.tmdl", "database\n\tcompatibilityLevel: 1606\n")
    write("model.tmdl", model_tmdl())
    write("relationships.tmdl", relationships_tmdl())
    write("expressions.tmdl", expressions_tmdl())
    write("cultures/en-US.tmdl", "cultureInfo en-US\n")
    for name, content in TABLES:
        write(f"tables/{name}.tmdl", content)

    dump(os.path.join(MODEL_DIR, "definition.pbism"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {"qnaEnabled": True},
    })
    dump(os.path.join(MODEL_DIR, ".platform"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": f"{PROJECT}"},
        "config": {"version": "2.0", "logicalId": "fb7070c8-387f-403a-9f93-478bff3c1428"},
    })
    dump(os.path.join(MODEL_DIR, ".pbi", "editorSettings.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/editorSettings/1.0.0/schema.json",
        "autodetectRelationships": False,
        "parallelQueryLoading": True,
        "typeDetectionEnabled": False,
        "relationshipImportEnabled": False,
        "runBackgroundAnalysis": True,
        "shouldNotifyUserOfNameConflictResolution": True,
    })
    dump(os.path.join(MODEL_DIR, "diagramLayout.json"), {
        "version": "1.1.0",
        "diagrams": [{
            "ordinal": 0,
            "scrollPosition": {"x": 0, "y": 0},
            "nodes": [
                {"location": {"x": 40, "y": 440}, "nodeIndex": "Fact_Sales", "nodeLineageTag": uid("table:Fact_Sales"), "size": {"height": 330, "width": 250}, "zIndex": 4},
                {"location": {"x": 430, "y": 20}, "nodeIndex": "Dim_Products", "nodeLineageTag": uid("table:Dim_Products"), "size": {"height": 330, "width": 250}, "zIndex": 1},
                {"location": {"x": 430, "y": 390}, "nodeIndex": "Dim_Customers", "nodeLineageTag": uid("table:Dim_Customers"), "size": {"height": 250, "width": 250}, "zIndex": 2},
                {"location": {"x": 430, "y": 690}, "nodeIndex": "Dim_Employees", "nodeLineageTag": uid("table:Dim_Employees"), "size": {"height": 250, "width": 250}, "zIndex": 3},
                {"location": {"x": 820, "y": 30}, "nodeIndex": "Dim_Date", "nodeLineageTag": uid("table:Dim_Date"), "size": {"height": 330, "width": 250}, "zIndex": 0},
                {"location": {"x": 40, "y": 20}, "nodeIndex": "Fact_Inventory", "nodeLineageTag": uid("table:Fact_Inventory"), "size": {"height": 250, "width": 250}, "zIndex": 5},
                {"location": {"x": 820, "y": 440}, "nodeIndex": "_Measures", "nodeLineageTag": uid("table:_Measures"), "size": {"height": 190, "width": 230}, "zIndex": 6},
            ],
            "name": "All tables",
            "zoomValue": 85,
            "pinKeyFieldsToTop": False,
            "showExtraHeaderInfo": False,
            "hideKeyFieldsWhenCollapsed": False,
            "tablesLocked": False,
        }],
        "selectedDiagram": "All tables",
        "defaultDiagram": "All tables",
    })
    dump(os.path.join(ROOT, f"{PROJECT}.pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{PROJECT}.Report"}}],
        "settings": {"enableAutoRecovery": True},
    })

    print(f"✔ Semantic model: {len(TABLES)} bảng, {len(MEASURES)} measures, {len(RELATIONSHIPS)} quan hệ → {MODEL_DIR}")


if __name__ == "__main__":
    build_model()
