#!/usr/bin/env python3
"""
Sinh phần Report (PBIR) của Power BI Project `Bao_Cao.pbip`:
4 trang — Tổng quan · Sản phẩm & Tồn kho · Khách hàng · Chi tiết khách hàng (drill-through, ẩn).

Mỗi visual là 1 file JSON theo schema Microsoft Fabric (PBIR 2.10.0),
tất cả trường đều trỏ đúng Entity/Property của TMDL do gen_model.py sinh.

Chạy:  python3 powerbi/tools/gen_report.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pbir_lib import *  # noqa: E402,F401,F403  (helper sinh JSON)

ROOT = os.path.dirname(HERE)
PROJECT = "Bao_Cao"
REPORT_DIR = os.path.join(ROOT, f"{PROJECT}.Report")
DEF = os.path.join(REPORT_DIR, "definition")

PAGE_OVERVIEW = "p_tongquan"
PAGE_PRODUCTS = "p_sanpham"
PAGE_CUSTOMERS = "p_khachhang"
PAGE_CUSTOMER_DETAIL = "p_chitiet_khachhang"

PAGE_SIZE = (1280, 720)  # 16:9
PAGES = [
    (PAGE_OVERVIEW, "Tổng quan điều hành", None),
    (PAGE_PRODUCTS, "Sản phẩm & Tồn kho", None),
    (PAGE_CUSTOMERS, "Khách hàng & Nhân viên", None),
    (PAGE_CUSTOMER_DETAIL, "Chi tiết khách hàng", "HiddenInViewMode"),
]

W, H = PAGE_SIZE


def vid(*parts) -> str:
    return hashlib.md5("|".join(parts).encode()).hexdigest()[:16]


# ===========================================================================
# TRANG 1 — TỔNG QUAN ĐIỀU HÀNH
# ===========================================================================
def page_overview() -> Canvas:
    cv = Canvas()
    # --- Header banner ---
    cv.add(vid("ov", "banner"), 0, 0, W, 62, textbox(
        [[run("MIS STORE", size=16, color=C["navy"], bold=True),
          run("   |   Báo cáo bán hàng & tồn kho — Tổng quan điều hành", size=11, color=C["muted"])]],
        background=C["white"], border=False, padding=10))

    # --- Slicers (góc phải header) ---
    cv.add(vid("ov", "sl_month"), 768, 8, 156, 50, slicer("Dim_Date", "YearMonth", "Tháng"))
    cv.add(vid("ov", "sl_cat"), 930, 8, 164, 50, slicer("Dim_Products", "category_name", "Danh mục"))
    cv.add(vid("ov", "sl_city"), 1100, 8, 168, 50, slicer("Dim_Customers", "city", "Thành phố"))

    # --- 4 KPI cards ---
    kpis = [
        ("Total Revenue", "Doanh thu (đơn completed)", C["navy"]),
        ("Total Orders", "Số đơn completed", C["blue"]),
        ("Avg Order Value", "Giá trị TB / đơn", C["teal"]),
        ("Total Customers", "Khách hàng đã mua", C["amber"]),
    ]
    x = 14
    for m, label, color in kpis:
        cv.add(vid("ov", "kpi", m), x, 72, 300, 78, card(m, label, color=color, size=20))
        x += 300 + 8

    # --- MoM KPI strip (2 cards) ---
    cv.add(vid("ov", "kpi_mom"), 14, 160, 300, 62, card(
        "MoM Growth %", "Tăng trưởng tháng gần nhất (MoM)", color=C["green"], size=18))
    cv.add(vid("ov", "kpi_mom_amt"), 322, 160, 300, 62, card(
        "MoM Growth Amount", "Chênh lệch doanh thu MoM", color=C["green"], size=18))
    cv.add(vid("ov", "kpi_lowstock"), 630, 160, 300, 62, card(
        "Low Stock Count", "SKU tồn kho thấp", color=C["red"], size=18))
    cv.add(vid("ov", "kpi_stockval"), 938, 160, 328, 62, card(
        "Total Inventory Value", "Giá trị tồn kho hiện tại", color=C["navy"], size=18))

    # --- Chart: doanh thu theo tháng (cột + đường MoM) ---
    cv.add(vid("ov", "chart_month"), 14, 232, 640, 250, combo_chart(
        col("Dim_Date", "YearMonth"), "Total Revenue", "MoM Growth %",
        "Doanh thu theo tháng & tăng trưởng MoM", bar_color=C["blue"], line_color=C["amber"]))

    # --- Donut: doanh thu theo danh mục ---
    cv.add(vid("ov", "donut_cat"), 662, 232, 300, 250, donut_chart(
        col("Dim_Products", "category_name"), "Total Revenue", "Cơ cấu doanh thu theo danh mục"))

    # --- Bar: doanh thu theo thành phố ---
    cv.add(vid("ov", "bar_city"), 970, 232, 296, 250, bar_chart(
        "clusteredBarChart", col("Dim_Customers", "city"), "Total Revenue",
        "Doanh thu theo thành phố", color=C["teal"], label_units=1000000))

    # --- Bar: doanh thu theo trạng thái đơn (đối chiếu) + Top nhân viên ---
    cv.add(vid("ov", "bar_status"), 14, 490, 400, 218, bar_chart(
        "clusteredBarChart", col("Fact_Sales", "order_status"), "Revenue All Statuses",
        "Doanh thu theo trạng thái đơn", color=C["amber"], label_units=1000000))

    cv.add(vid("ov", "bar_emp"), 422, 490, 420, 218, bar_chart(
        "clusteredBarChart", col("Dim_Employees", "employee_name"), "Total Revenue",
        "Doanh thu theo nhân viên bán hàng", color=C["navy"], label_units=1000000))

    # --- Table: Top 5 sản phẩm ---
    top5 = table_visual(
        [("c", "Dim_Products", "product_name"), ("m", "Total Revenue"), ("m", "Total Quantity"), ("m", "Revenue Share %")],
        "Top 5 sản phẩm theo doanh thu",
        column_widths={"_Measures.Total Revenue": 120, "_Measures.Total Quantity": 90, "_Measures.Revenue Share %": 90},
    )
    top5["query"]["sortDefinition"] = sort_by(meas("Total Revenue"), "Descending")
    cv.add(vid("ov", "tbl_top5"), 850, 490, 416, 218, top5,
           filters=[filter_topn("Dim_Products", "product_name", "Fact_Sales", "completed_revenue", 5)])

    return cv


# ===========================================================================
# TRANG 2 — SẢN PHẨM & TỒN KHO
# ===========================================================================
def page_products() -> Canvas:
    cv = Canvas()
    cv.add(vid("pr", "banner"), 0, 0, W, 62, textbox(
        [[run("MIS STORE", size=16, color=C["navy"], bold=True),
          run("   |   Sản phẩm & Tồn kho — Bán chạy, cơ cấu danh mục và cảnh báo tồn thấp", size=11, color=C["muted"])]],
        background=C["white"], border=False, padding=10))
    cv.add(vid("pr", "sl_month"), 930, 8, 160, 50, slicer("Dim_Date", "YearMonth", "Tháng"))
    cv.add(vid("pr", "sl_cat"), 1100, 8, 168, 50, slicer("Dim_Products", "category_name", "Danh mục"))

    # KPI hàng 1
    cv.add(vid("pr", "kpi_qty"), 14, 72, 300, 70, card("Total Quantity", "Sản phẩm đã bán (completed)", color=C["blue"], size=20))
    cv.add(vid("pr", "kpi_sold"), 322, 72, 300, 70, card("Products Sold", "Số SKU có phát sinh bán", color=C["teal"], size=20))
    cv.add(vid("pr", "kpi_low"), 630, 72, 300, 70, card("Low Stock Count", "SKU tồn kho thấp (≤ ngưỡng)", color=C["red"], size=20))
    cv.add(vid("pr", "kpi_lowval"), 938, 72, 328, 70, card("Low Stock Value", "Giá trị tồn kho thấp", color=C["amber"], size=18))

    # Top 10 sản phẩm theo doanh thu
    top10 = bar_chart("barChart", col("Dim_Products", "product_name"), "Total Revenue",
                      "Top 10 sản phẩm bán chạy theo doanh thu", color=C["blue"],
                      sort_dir="Descending", label_units=1000000, label_precision=1)
    cv.add(vid("pr", "bar_top10"), 14, 150, 620, 330, top10,
           filters=[filter_topn("Dim_Products", "product_name", "Fact_Sales", "completed_revenue", 10)])

    # Doanh thu theo danh mục (cột dọc, kèm số lượng)
    cv.add(vid("pr", "col_cat"), 642, 150, 332, 330, bar_chart(
        "clusteredColumnChart", col("Dim_Products", "category_name"), "Total Revenue",
        "Doanh thu theo danh mục", color=C["teal"], label_units=1000000, label_precision=1))

    # Tồn kho thấp — bảng cảnh báo
    low = table_visual(
        [("c", "Dim_Products", "sku"), ("c", "Dim_Products", "product_name"),
         ("c", "Fact_Inventory", "stock_quantity"), ("c", "Fact_Inventory", "reorder_level"),
         ("m", "Units Sold"), ("m", "Total Revenue")],
        "Cảnh báo tồn kho thấp — cần nhập hàng",
        column_widths={"Fact_Inventory.stock_quantity": 70, "Fact_Inventory.reorder_level": 70,
                       "_Measures.Units Sold": 70, "_Measures.Total Revenue": 95},
    )
    low["query"]["sortDefinition"] = sort_by(col("Fact_Inventory", "stock_quantity"), "Ascending")
    cv.add(vid("pr", "tbl_low"), 984, 150, 282, 330, low,
           filters=[filter_categorical("Dim_Products", "is_low_stock", [1], lit_type="int")])

    # Doanh thu theo nhân viên + Số lượng bán theo danh mục
    cv.add(vid("pr", "bar_qty_cat"), 14, 490, 418, 218, bar_chart(
        "clusteredBarChart", col("Dim_Products", "category_name"), "Total Quantity",
        "Số lượng bán theo danh mục", color=C["amber"], label_units=0, label_precision=0))

    cv.add(vid("pr", "bar_emp2"), 440, 490, 402, 218, bar_chart(
        "clusteredBarChart", col("Dim_Employees", "employee_name"), "Total Revenue",
        "Doanh thu theo nhân viên", color=C["navy"], label_units=1000000, label_precision=1))

    # Bảng chi tiết sản phẩm — tồn kho hiện tại
    detail = table_visual(
        [("c", "Dim_Products", "sku"), ("c", "Dim_Products", "product_name"), ("c", "Dim_Products", "category_name"),
         ("c", "Fact_Inventory", "stock_quantity"), ("c", "Fact_Inventory", "reorder_level"),
         ("m", "Total Inventory Value")],
        "Tồn kho hiện tại theo sản phẩm",
        column_widths={"Fact_Inventory.stock_quantity": 70, "Fact_Inventory.reorder_level": 70,
                       "_Measures.Total Inventory Value": 130},
    )
    detail["query"]["sortDefinition"] = sort_by(meas("Total Inventory Value"), "Descending")
    cv.add(vid("pr", "tbl_detail"), 850, 490, 416, 218, detail)

    return cv


# ===========================================================================
# TRANG 3 — KHÁCH HÀNG & NHÂN VIÊN
# ===========================================================================
def page_customers() -> Canvas:
    cv = Canvas()
    cv.add(vid("cu", "banner"), 0, 0, W, 62, textbox(
        [[run("MIS STORE", size=16, color=C["navy"], bold=True),
          run("   |   Khách hàng & Nhân viên — Ai mua nhiều, mua lại, ở đâu và ai bán giỏi", size=11, color=C["muted"])]],
        background=C["white"], border=False, padding=10))
    cv.add(vid("cu", "sl_month"), 930, 8, 160, 50, slicer("Dim_Date", "YearMonth", "Tháng"))
    cv.add(vid("cu", "sl_city"), 1100, 8, 168, 50, slicer("Dim_Customers", "city", "Thành phố"))

    cv.add(vid("cu", "kpi_cust"), 14, 72, 300, 70, card("Total Customers", "Khách hàng đã mua", color=C["navy"], size=20))
    cv.add(vid("cu", "kpi_new"), 322, 72, 300, 70, card("New Customers", "Khách mới trong kỳ", color=C["teal"], size=20))
    cv.add(vid("cu", "kpi_ret"), 630, 72, 300, 70, card("Returning Customers", "Khách quay lại", color=C["blue"], size=20))
    cv.add(vid("cu", "kpi_repeat"), 938, 72, 328, 70, card("Repeat Rate %", "Tỷ lệ khách mua lại (≥ 2 đơn)", color=C["amber"], size=20))

    # Khách mới vs quay lại theo tháng — cột xếp chồng (columnChart = stacked column)
    # 2 measure cùng nằm ở trục Y, KHÔNG dùng thêm role Series (tránh trùng 1 measure ở 2 role)
    stack = bar_chart("columnChart", col("Dim_Date", "YearMonth"), "New Customers",
                      "Khách mới vs khách quay lại theo tháng", color=C["teal"], labels=True,
                      label_position="InsideEnd")
    stack["query"]["queryState"]["Y"] = {"projections": [proj(meas("New Customers")), proj(meas("Returning Customers"))]}
    stack["query"]["sortDefinition"] = sort_by(col("Dim_Date", "YearMonth"), "Ascending")
    stack["objects"]["legend"] = legend_style(show=True, position="Top")
    stack["objects"].pop("dataPoint", None)  # xếp chồng: dùng bảng màu theme cho từng series
    cv.add(vid("cu", "col_newret"), 14, 150, 620, 250, stack)

    # Top khách hàng (bảng)
    topc = table_visual(
        [("c", "Dim_Customers", "customer_name"), ("c", "Dim_Customers", "city"),
         ("m", "Total Orders"), ("m", "Total Revenue"), ("m", "Avg Order Value")],
        "Khách hàng theo doanh thu (drill-through: chuột phải → Drill through)",
        column_widths={"_Measures.Total Orders": 55, "_Measures.Total Revenue": 105, "_Measures.Avg Order Value": 100},
    )
    topc["query"]["sortDefinition"] = sort_by(meas("Total Revenue"), "Descending")
    cv.add(vid("cu", "tbl_topcust"), 642, 150, 624, 250, topc)

    # Doanh thu theo thành phố
    cv.add(vid("cu", "bar_city"), 14, 408, 400, 300, bar_chart(
        "clusteredBarChart", col("Dim_Customers", "city"), "Total Revenue",
        "Doanh thu theo thành phố", color=C["teal"], label_units=1000000, label_precision=1))

    # Doanh thu theo vai trò nhân viên
    cv.add(vid("cu", "donut_role"), 422, 408, 330, 300, donut_chart(
        col("Dim_Employees", "role"), "Total Revenue", "Doanh thu theo vai trò nhân viên"))

    # Bảng hiệu suất nhân viên
    emps = table_visual(
        [("c", "Dim_Employees", "employee_name"), ("c", "Dim_Employees", "role"),
         ("m", "Total Orders"), ("m", "Total Revenue"), ("m", "Avg Order Value")],
        "Hiệu suất nhân viên bán hàng",
        column_widths={"_Measures.Total Orders": 55, "_Measures.Total Revenue": 110, "_Measures.Avg Order Value": 100},
    )
    emps["query"]["sortDefinition"] = sort_by(meas("Total Revenue"), "Descending")
    cv.add(vid("cu", "tbl_emp"), 760, 408, 506, 300, emps)

    return cv


# ===========================================================================
# TRANG 4 — CHI TIẾT KHÁCH HÀNG (DRILL-THROUGH, ẨN)
# ===========================================================================
def page_customer_detail() -> Canvas:
    cv = Canvas()
    cv.add(vid("cd", "banner"), 0, 0, W, 62, textbox(
        [[run("MIS STORE", size=16, color=C["navy"], bold=True),
          run("   |   Chi tiết khách hàng (drill-through từ trang Khách hàng)", size=11, color=C["muted"])]],
        background=C["white"], border=False, padding=10))
    cv.add(vid("cd", "back"), 8, 10, 34, 42, back_button())

    cv.add(vid("cd", "name"), 52, 72, 1214, 54, card(
        "Selected Customer Name", "Khách hàng đang chọn", color=C["navy"], size=18))

    # Thẻ thông tin khách hàng đang chọn (dùng measure phụ trợ)
    cv.add(vid("cd", "kpi_cust_name"), 52, 134, 380, 70, card(
        "Selected Customer Revenue", "Doanh thu khách đang chọn", color=C["navy"], size=18))
    cv.add(vid("cd", "kpi_cust_orders"), 440, 134, 300, 70, card(
        "Selected Customer Orders", "Số đơn completed", color=C["blue"], size=20))
    cv.add(vid("cd", "kpi_cust_city"), 748, 134, 250, 70, card(
        "Selected Customer City", "Thành phố", color=C["teal"], size=16))
    cv.add(vid("cd", "kpi_cust_phone"), 1006, 134, 260, 70, card(
        "Selected Customer Phone", "Điện thoại", color=C["muted"], size=16))

    # Đơn hàng của khách (bảng chi tiết)
    orders_tbl = table_visual(
        [("c", "Fact_Sales", "order_code"), ("c", "Fact_Sales", "order_day"),
         ("c", "Fact_Sales", "order_status"), ("m", "Total Quantity"), ("m", "Total Revenue")],
        "Các đơn hàng của khách đang chọn",
        column_widths={"Fact_Sales.order_code": 110, "Fact_Sales.order_day": 90,
                       "Fact_Sales.order_status": 80, "_Measures.Total Revenue": 110},
    )
    orders_tbl["query"]["sortDefinition"] = sort_by(col("Fact_Sales", "order_day"), "Descending")
    cv.add(vid("cd", "tbl_orders"), 52, 212, 560, 300, orders_tbl)

    # Sản phẩm khách đã mua
    prods_tbl = table_visual(
        [("c", "Dim_Products", "product_name"), ("c", "Dim_Products", "category_name"),
         ("m", "Total Quantity"), ("m", "Total Revenue")],
        "Sản phẩm khách đã mua",
        column_widths={"_Measures.Total Quantity": 70, "_Measures.Total Revenue": 110},
    )
    prods_tbl["query"]["sortDefinition"] = sort_by(meas("Total Revenue"), "Descending")
    cv.add(vid("cd", "tbl_prods"), 620, 212, 646, 300, prods_tbl)

    cv.add(vid("cd", "line_day"), 52, 520, 1214, 188, line_chart(
        col("Fact_Sales", "order_day"), "Total Revenue", "Doanh thu theo ngày (trong ngữ cảnh khách đang chọn)",
        color=C["blue"], labels=False))

    return cv


# ===========================================================================
# Metadata cấp trang & báo cáo
# ===========================================================================
def page_json(name: str, display: str, visibility: str | None = None, binding=None, filters=None) -> dict:
    d = {
        "$schema": SCHEMA_PAGE,
        "name": name,
        "displayName": display,
        "displayOption": "FitToPage",
        "height": H,
        "width": W,
        "objects": {
            "background": [{"properties": {"color": solid(C["bg"]), "transparency": lit_num(0)}}],
            "outspace": [{"properties": {"color": solid(C["bg"])}}],
        },
    }
    if visibility:
        d["visibility"] = visibility
    if filters:
        d["filterConfig"] = {"filters": filters}
    if binding:
        d["pageBinding"] = binding
        d["type"] = "Drillthrough"
    return d


def report_json() -> dict:
    return {
        "$schema": SCHEMA_REPORT,
        "themeCollection": {
            "customTheme": {
                "name": "MIS_Store_Theme.json",
                "reportVersionAtImport": {"visual": "2.10.0", "report": "3.3.0", "page": "2.1.0"},
                "type": "RegisteredResources",
            },
        },
        "objects": {
            "outspacePane": [{"properties": {"expanded": lit_bool(False)}}],
            "section": [{"properties": {"verticalAlignment": lit_str("Top")}}],
        },
        "resourcePackages": [
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "MIS_Store_Theme.json", "path": "MIS_Store_Theme.json", "type": "CustomTheme"}]},
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
            "customMemoryLimit": "1048576",
            "customTimeoutLimit": "225",
        },
    }


def theme_json() -> dict:
    return {
        "name": "MIS_Store_Theme",
        "dataColors": ["#1F5FA8", "#1B8A9A", "#E08A2E", "#123A63", "#7A5EA8", "#2E7D32", "#C0392B", "#5B6B7C"],
        "foreground": "#1B2A3A",
        "foregroundNeutralSecondary": "#5B6B7C",
        "background": "#FFFFFF",
        "backgroundLight": "#F4F6FA",
        "tableAccent": "#1F5FA8",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#123A63"},
            "header": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": "#123A63"},
            "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#1B2A3A"},
            "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 24, "color": "#123A63"},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": "#D9E1EC"}}, "radius": 8, "width": 1}],
                "dropShadow": [{"show": False}],
                "visualHeader": [{"show": False}],
                "title": [{"show": True, "fontColor": {"solid": {"color": "#123A63"}},
                           "fontSize": 11, "bold": True, "alignment": "left"}],
            }},
            "slicer": {"*": {
                "header": [{"fontFamily": "Segoe UI Semibold", "textSize": 10,
                            "fontColor": {"solid": {"color": "#123A63"}}}],
                "items": [{"fontFamily": "Segoe UI", "textSize": 10,
                           "fontColor": {"solid": {"color": "#1B2A3A"}}}],
            }},
            "page": {"*": {
                "background": [{"color": {"solid": {"color": "#F4F6FA"}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": "#F4F6FA"}}}],
            }},
        },
    }


# ===========================================================================
# Build
# ===========================================================================
def build_report() -> None:
    if os.path.isdir(DEF):
        shutil.rmtree(DEF)
    os.makedirs(DEF, exist_ok=True)

    pages = {
        PAGE_OVERVIEW: page_overview(),
        PAGE_PRODUCTS: page_products(),
        PAGE_CUSTOMERS: page_customers(),
        PAGE_CUSTOMER_DETAIL: page_customer_detail(),
    }

    # Trang drill-through: khai báo tham số lọc theo customer_name
    drill_filter_name = "drill_customer_name"
    drill_param_name = "drill_customer_name_param"
    drill_filter = {
        "name": drill_filter_name,
        "field": col("Dim_Customers", "customer_name"),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "d", "Entity": "Dim_Customers", "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "customer_name"}}],
                "Values": [[raw_lit("''")]],
            }}}],
        },
        "howCreated": "Drillthrough",
    }
    binding = {
        "name": "drill_customer_binding",
        "type": "Drillthrough",
        "parameters": [{
            "name": drill_param_name,
            "boundFilter": drill_filter_name,
            "fieldExpr": col("Dim_Customers", "customer_name"),
        }],
    }

    page_meta = {
        PAGE_OVERVIEW: page_json(PAGE_OVERVIEW, "Tổng quan điều hành"),
        PAGE_PRODUCTS: page_json(PAGE_PRODUCTS, "Sản phẩm & Tồn kho"),
        PAGE_CUSTOMERS: page_json(PAGE_CUSTOMERS, "Khách hàng & Nhân viên"),
        PAGE_CUSTOMER_DETAIL: page_json(PAGE_CUSTOMER_DETAIL, "Chi tiết khách hàng",
                                         visibility="HiddenInViewMode", binding=binding,
                                         filters=[drill_filter]),
    }

    for pname, display, visibility in PAGES:
        pdir = os.path.join(DEF, "pages", pname)
        dump(os.path.join(pdir, "page.json"), page_meta[pname])
        for item in pages[pname].items:
            dump(os.path.join(pdir, "visuals", item["name"], "visual.json"), item)

    dump(os.path.join(DEF, "pages", "pages.json"), {
        "$schema": SCHEMA_PAGES,
        "pageOrder": [p[0] for p in PAGES],
        "activePageName": PAGE_OVERVIEW,
    })
    dump(os.path.join(DEF, "report.json"), report_json())
    dump(os.path.join(DEF, "version.json"), {"$schema": SCHEMA_VERSION, "version": "2.0.0"})
    dump(os.path.join(REPORT_DIR, "definition.pbir"), {
        "$schema": SCHEMA_PBIR,
        "version": "4.0",
        "datasetReference": {"byPath": {"path": f"../{PROJECT}.SemanticModel"}},
    })
    dump(os.path.join(REPORT_DIR, ".platform"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": f"{PROJECT} — Báo cáo bán hàng & tồn kho MIS Store"},
        "config": {"version": "2.0", "logicalId": "35f891fb-3e17-4862-80e3-d984d1283702"},
    })
    dump(os.path.join(REPORT_DIR, "StaticResources", "RegisteredResources", "MIS_Store_Theme.json"), theme_json())

    total = sum(len(c.items) for c in pages.values())
    print(f"✔ Report: {len(PAGES)} trang, {total} visual → {REPORT_DIR}")


if __name__ == "__main__":
    build_report()
