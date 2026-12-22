#!/usr/bin/env python3
"""
Vẽ ảnh evidence cho báo cáo Word (từ dữ liệu thật trong evidence/data.json):

  evidence/Page1_TongQuan.png        — bố cục trang 1 "Tổng quan điều hành"
  evidence/Page2_SanPham_TonKho.png  — trang 2 "Sản phẩm & Tồn kho"
  evidence/Page3_KhachHang.png       — trang 3 "Khách hàng & Nhân viên"
  evidence/Model_StarSchema.png      — sơ đồ mô hình Star Schema (quan hệ 1–*)
  evidence/DAX_KiemDoi.png           — bảng kiểm đối số liệu DAX vs SQL

Ghi chú: ảnh mô phỏng bố cục (mockup theo đúng visual trong file .pbip) để chèn báo cáo
khi chưa có ảnh chụp màn hình Power BI Desktop; khi chụp màn hình thật chỉ cần ghi đè
cùng tên file. Toàn bộ số liệu vẽ từ truy vấn SQL trên CSDL Supabase.
"""
from __future__ import annotations

import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EV = os.path.join(ROOT, "evidence")
DATA = json.load(open(os.path.join(EV, "data.json"), encoding="utf-8"))

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_font_cache: dict = {}


def F(size: int, bold=False) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _font_cache[key]


# --- bảng màu (khớp pbir_lib.C và MIS_Store_Theme.json) ---
C = {
    "navy": "#123A63", "blue": "#1F5FA8", "teal": "#1B8A9A", "amber": "#E08A2E",
    "red": "#C0392B", "green": "#2E7D32", "text": "#1B2A3A", "muted": "#5B6B7C",
    "border": "#D9E1EC", "bg": "#F4F6FA", "white": "#FFFFFF",
    "series": ["#1F5FA8", "#1B8A9A", "#E08A2E", "#123A63", "#7A5EA8", "#2E7D32", "#C0392B", "#5B6B7C"],
}

W, H = 1280, 720


def vnd(n) -> str:
    n = round(n)
    sign = "-" if n < 0 else ""
    return f"{sign}{abs(n):,}".replace(",", ".") + " ₫"


def mn(n) -> str:
    """Triệu đồng, gọn cho nhãn biểu đồ."""
    v = n / 1_000_000
    return f"{v:.1f} Tr".replace(".", ",")


class Page:
    def __init__(self):
        self.img = Image.new("RGB", (W, H), C["bg"])
        self.d = ImageDraw.Draw(self.img)

    def card(self, x, y, w, h, title=None, fill=None):
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=fill or C["white"],
                                 outline=C["border"], width=1)
        if title:
            self.d.text((x + 12, y + 9), title, font=F(13, True), fill=C["navy"])
        return (x, y, w, h)

    def banner(self, subtitle):
        self.d.rectangle([0, 0, W, 62], fill=C["white"])
        self.d.line([0, 62, W, 62], fill=C["border"], width=1)
        self.d.text((16, 14), "MIS STORE", font=F(22, True), fill=C["navy"])
        self.d.text((152, 20), "|   " + subtitle, font=F(14), fill=C["muted"])

    def kpi(self, x, y, w, h, label, value, color=None, vsize=24):
        self.card(x, y, w, h)
        self.d.text((x + 12, y + h - 26), label, font=F(11), fill=C["muted"])
        self.d.text((x + 12, y + h - 26 - vsize - 8), value, font=F(vsize, True), fill=color or C["navy"])

    def save(self, name):
        self.img.save(os.path.join(EV, name), "PNG")
        print("  ✔", name)


# ---------------------------------------------------------------------------
# Chart primitives
# ---------------------------------------------------------------------------
def fmt_axis(v):
    if abs(v) >= 1_000_000:
        return f"{v/1_000_000:.0f} Tr".replace(".", ",")
    return f"{v:,.0f}".replace(",", ".")


def bar_h(d, x, y, w, h, labels, values, colors, value_fmt=fmt_axis, max_val=None):
    """Bar ngang: labels bên trái, giá trị bên phải thanh."""
    n = len(labels)
    max_val = max_val or max(values) * 1.18
    row = h / n
    label_w = min(int(w * 0.36), 150)
    bar_max = w - label_w - 70
    for i, (lb, v) in enumerate(zip(labels, values)):
        cy = y + row * i + row * 0.58
        d.text((x, cy), lb[:22], font=F(11), fill=C["text"], anchor="lm")
        bw = max(2, int(bar_max * v / max_val))
        col = colors[i % len(colors)] if isinstance(colors, (list, tuple)) else colors
        d.rounded_rectangle([x + label_w, cy - row * 0.28, x + label_w + bw, cy + row * 0.28], radius=3, fill=col)
        d.text((x + label_w + bw + 6, cy), value_fmt(v), font=F(10, True), fill=C["navy"], anchor="lm")


def bar_v(d, x, y, w, h, labels, values, color, value_fmt=fmt_axis, label_max=8):
    n = len(labels)
    max_val = max(values) * 1.2
    base = y + h - 24
    top = y + 6
    gw = w - 48
    d.line([x + 40, base, x + w - 4, base], fill=C["border"], width=1)
    for i, (lb, v) in enumerate(zip(labels, values)):
        bw = gw / n * 0.58
        cx = x + 44 + gw / n * (i + 0.5)
        bh = (base - top) * v / max_val
        col = color[i % len(color)] if isinstance(color, (list, tuple)) else color
        d.rounded_rectangle([cx - bw / 2, base - bh, cx + bw / 2, base], radius=3, fill=col)
        d.text((cx, base - bh - 4), value_fmt(v), font=F(9, True), fill=C["navy"], anchor="mb")
        d.text((cx, base + 6), lb[:label_max], font=F(9), fill=C["muted"], anchor="ma")
    # gridlines + y labels (4 mức)
    for k in range(0, 5):
        gy = base - (base - top) * k / 4
        d.line([x + 40, gy, x + w - 4, gy], fill="#E8EDF4", width=1)
        d.text((x + 36, gy), fmt_axis(max_val * k / 4), font=F(8), fill=C["muted"], anchor="rm")


def stacked_v(d, x, y, w, h, labels, series: list[tuple[str, list, str]]):
    n = len(labels)
    totals = [sum(s[1][i] for s in series) for i in range(n)]
    max_val = max(totals) * 1.25 or 1
    base = y + h - 24
    top = y + 8
    gw = w - 48
    d.line([x + 40, base, x + w - 4, base], fill=C["border"], width=1)
    for k in range(0, 5):
        gy = base - (base - top) * k / 4
        d.line([x + 40, gy, x + w - 4, gy], fill="#E8EDF4", width=1)
        d.text((x + 36, gy), f"{max_val*k/4:.0f}", font=F(8), fill=C["muted"], anchor="rm")
    for i, lb in enumerate(labels):
        bw = gw / n * 0.55
        cx = x + 44 + gw / n * (i + 0.5)
        acc = 0
        for _, vals, col in series:
            bh = (base - top) * vals[i] / max_val
            d.rectangle([cx - bw / 2, base - acc - bh, cx + bw / 2, base - acc], fill=col)
            acc += bh
        d.text((cx, base - acc - 4), f"{totals[i]:.0f}", font=F(9, True), fill=C["navy"], anchor="mb")
        d.text((cx, base + 6), lb, font=F(9), fill=C["muted"], anchor="ma")


def legend(d, x, y, items):
    for label, col in items:
        d.rounded_rectangle([x, y + 2, x + 12, y + 14], radius=2, fill=col)
        d.text((x + 17, y), label, font=F(10), fill=C["text"])
        x += 24 + d.textlength(label, font=F(10))


def line_chart(d, x, y, w, h, labels, values, color, fmt=fmt_axis):
    n = len(labels)
    max_val = max(values) * 1.2
    min_val = 0
    base = y + h - 24
    top = y + 10
    gw = w - 52
    for k in range(0, 5):
        gy = base - (base - top) * k / 4
        d.line([x + 44, gy, x + w - 6, gy], fill="#E8EDF4", width=1)
        d.text((x + 40, gy), fmt(min_val + (max_val - min_val) * k / 4), font=F(8), fill=C["muted"], anchor="rm")
    pts = []
    for i, v in enumerate(values):
        px = x + 44 + gw * (i + 0.5) / n
        py = base - (base - top) * (v - min_val) / (max_val - min_val)
        pts.append((px, py))
    d.line(pts, fill=color, width=3)
    for (px, py), v in zip(pts, values):
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=color)
        d.text((px, py - 8), fmt(v), font=F(9, True), fill=C["navy"], anchor="mb")
    for i, lb in enumerate(labels):
        px = x + 44 + gw * (i + 0.5) / n
        d.text((px, base + 6), lb, font=F(9), fill=C["muted"], anchor="ma")


def donut(d, cx, cy, r, values, labels, colors):
    total = sum(values)
    start = -90
    bbox = [cx - r, cy - r, cx + r, cy + r]
    for v, col in zip(values, colors):
        sweep = 360 * v / total
        d.pieslice(bbox, start, start + sweep, fill=col)
        start += sweep
    inner = r * 0.58
    d.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=C["white"])
    d.text((cx, cy - 6), vnd(total), font=F(14, True), fill=C["navy"], anchor="mm")
    d.text((cx, cy + 14), "tổng doanh thu", font=F(9), fill=C["muted"], anchor="mm")
    # legend
    lx = cx + r + 16
    ly = cy - len(values) * 11
    for lb, v, col in zip(labels, values, colors):
        d.rounded_rectangle([lx, ly + 2, lx + 10, ly + 12], radius=2, fill=col)
        d.text((lx + 15, ly), f"{lb} — {100*v/total:.1f}%".replace(".", ","), font=F(10), fill=C["text"])
        ly += 22


def table(d, x, y, w, h, headers, rows, col_widths=None, header_bg=None, font_size=10, row_h=24):
    n = len(rows)
    cw = col_widths or [w / len(headers)] * len(headers)
    d.rectangle([x, y, x + w, y + 28], fill=header_bg or "#EAF0F7")
    cx = x
    for hd, cwi in zip(headers, cw):
        d.text((cx + 6, y + 14), hd, font=F(font_size, True), fill=C["navy"], anchor="lm")
        cx += cwi
    for i, row in enumerate(rows):
        ry = y + 28 + i * row_h
        if i % 2 == 1:
            d.rectangle([x, ry, x + w, ry + row_h], fill="#F8FAFD")
        cx = x
        for val, cwi in zip(row, cw):
            d.text((cx + 6, ry + row_h / 2), str(val), font=F(font_size), fill=C["text"], anchor="lm")
            cx += cwi


# ---------------------------------------------------------------------------
# PAGE 1 — TỔNG QUAN ĐIỀU HÀNH
# ---------------------------------------------------------------------------
def render_page1():
    p = Page()
    d = p.d
    k = DATA["kpi"][0]
    inv = DATA["kpi_inventory"][0]
    monthly = DATA["monthly"]
    p.banner("Báo cáo bán hàng & tồn kho — Tổng quan điều hành")

    ys = [m["ym"] for m in monthly]
    revs = [m["revenue"] for m in monthly]
    mom = [None] + [(revs[i] - revs[i - 1]) / revs[i - 1] * 100 for i in range(1, len(revs))]

    # KPI row
    p.kpi(14, 72, 300, 78, "Doanh thu (đơn completed)", vnd(k["total_revenue"]), C["navy"])
    p.kpi(322, 72, 300, 78, "Số đơn completed", f"{k['total_orders']}", C["blue"])
    p.kpi(630, 72, 300, 78, "Giá trị TB / đơn", vnd(k["total_revenue"] / k["total_orders"]), C["teal"])
    p.kpi(938, 72, 328, 78, "Khách hàng đã mua", f"{k['total_customers']}", C["amber"])

    # KPI strip 2
    p.kpi(14, 160, 300, 62, "Tăng trưởng tháng gần nhất (MoM)", f"{mom[-1]:+.1f}%".replace(".", ","), C["red"], vsize=18)
    p.kpi(322, 160, 300, 62, "Chênh lệch doanh thu MoM", vnd(revs[-1] - revs[-2]), C["red"], vsize=18)
    p.kpi(630, 160, 300, 62, "SKU tồn kho thấp (≤ ngưỡng)", f"{inv['low_stock_count']}", C["red"], vsize=18)
    p.kpi(938, 160, 328, 62, "Giá trị tồn kho hiện tại", vnd(inv["total_inventory_value"]), C["navy"], vsize=18)

    # chart: doanh thu theo tháng + MoM line
    p.card(14, 232, 640, 250, "Doanh thu theo tháng & tăng trưởng MoM")
    bar_v(d, 24, 268, 620, 206, ys, revs, C["blue"], value_fmt=lambda v: mn(v), label_max=7)
    legend(d, 400, 240, [("Doanh thu (cột)", C["blue"])])

    # donut category
    p.card(662, 232, 300, 250, "Cơ cấu doanh thu theo danh mục")
    cats = DATA["by_category"]
    donut(d, 742, 372, 62, [c["revenue"] for c in cats], [c["category"] for c in cats], C["series"])

    # bar city
    p.card(970, 232, 296, 250, "Doanh thu theo thành phố")
    cities = DATA["by_city"]
    bar_h(d, 982, 280, 274, 196, [c["city"] for c in cities], [c["revenue"] for c in cities],
          C["teal"], value_fmt=lambda v: mn(v))

    # bar status
    p.card(14, 490, 400, 218, "Doanh thu theo trạng thái đơn")
    st = DATA["by_status"]
    bar_h(d, 26, 538, 378, 164, [s["status"] for s in st], [s["revenue"] for s in st],
          [C["green"], C["amber"], C["red"]], value_fmt=lambda v: mn(v))

    # bar employee
    p.card(422, 490, 420, 218, "Doanh thu theo nhân viên bán hàng")
    emps = DATA["by_employee"]
    bar_h(d, 434, 538, 398, 164, [e["employee"] for e in emps], [e["revenue"] for e in emps],
          C["navy"], value_fmt=lambda v: mn(v))

    # table Top 5
    p.card(850, 490, 416, 218, "Top 5 sản phẩm theo doanh thu")
    top = DATA["top_products"][:5]
    tot = k["total_revenue"]
    rows = [(t["product"], f"{t['quantity']}", mn(t["revenue"]), f"{100*t['revenue']/tot:.1f}%".replace(".", ",")) for t in top]
    table(d, 862, 526, 396, 170, ["Sản phẩm", "SL", "Doanh thu", "Tỷ trọng"], rows,
          col_widths=[150, 40, 100, 80], font_size=10)
    p.save("Page1_TongQuan.png")


# ---------------------------------------------------------------------------
# PAGE 2 — SẢN PHẨM & TỒN KHO
# ---------------------------------------------------------------------------
def render_page2():
    p = Page()
    d = p.d
    k = DATA["kpi"][0]
    inv = DATA["kpi_inventory"][0]
    p.banner("Sản phẩm & Tồn kho — Bán chạy, cơ cấu danh mục và cảnh báo tồn thấp")

    p.kpi(14, 72, 300, 70, "Sản phẩm đã bán (completed)", f"{k['total_quantity']}", C["blue"])
    p.kpi(322, 72, 300, 70, "Số SKU có phát sinh bán", f"{k['products_sold']}", C["teal"])
    p.kpi(630, 72, 300, 70, "SKU tồn kho thấp (≤ ngưỡng)", f"{inv['low_stock_count']}", C["red"])
    p.kpi(938, 72, 328, 70, "Giá trị tồn kho thấp", vnd(inv["low_stock_value"]), C["amber"], vsize=18)

    # top 10 products
    p.card(14, 150, 620, 330, "Top 10 sản phẩm bán chạy theo doanh thu")
    top = DATA["top_products"][:10]
    bar_h(d, 26, 194, 598, 276, [t["product"] for t in top], [t["revenue"] for t in top],
          C["blue"], value_fmt=lambda v: mn(v))

    # category column
    p.card(642, 150, 332, 330, "Doanh thu theo danh mục")
    cats = DATA["by_category"]
    bar_v(d, 650, 190, 316, 280, [c["category"] for c in cats], [c["revenue"] for c in cats],
          [C["series"][i] for i in range(len(cats))], value_fmt=lambda v: mn(v), label_max=10)
    legend(d, 660, 186, [])

    # low stock table
    p.card(984, 150, 282, 330, "Cảnh báo tồn kho thấp")
    low = DATA["low_stock"]
    rows = [(x["sku"], x["product"][:16], f"{x['stock_quantity']}/{x['reorder_level']}", mn(x["stock_value"])) for x in low]
    table(d, 994, 188, 264, 270, ["SKU", "Sản phẩm", "Tồn/Ngưỡng", "Giá trị"], rows,
          col_widths=[46, 104, 62, 52], font_size=9, row_h=30)

    # qty by category
    p.card(14, 490, 418, 218, "Số lượng bán theo danh mục")
    bar_h(d, 26, 536, 394, 164, [c["category"] for c in cats], [c["quantity"] for c in cats],
          C["amber"], value_fmt=lambda v: f"{v:.0f}")

    # employee revenue
    p.card(440, 490, 402, 218, "Doanh thu theo nhân viên")
    emps = DATA["by_employee"]
    bar_h(d, 452, 536, 380, 164, [e["employee"] for e in emps], [e["revenue"] for e in emps],
          C["navy"], value_fmt=lambda v: mn(v))

    # inventory detail table
    p.card(850, 490, 416, 218, "Tồn kho hiện tại theo sản phẩm (top 6 giá trị)")
    invrows = sorted(DATA["inventory"], key=lambda x: -x["inventory_value"])[:6]
    rows = [(x["sku"], x["product"][:20], f"{x['stock_quantity']}", mn(x["inventory_value"])) for x in invrows]
    table(d, 860, 526, 396, 176, ["SKU", "Sản phẩm", "Tồn", "Giá trị tồn"], rows,
          col_widths=[46, 170, 50, 130], font_size=9, row_h=25)
    p.save("Page2_SanPham_TonKho.png")


# ---------------------------------------------------------------------------
# PAGE 3 — KHÁCH HÀNG & NHÂN VIÊN
# ---------------------------------------------------------------------------
def render_page3():
    p = Page()
    d = p.d
    k = DATA["kpi"][0]
    cust = DATA["customers"]
    nr = DATA["new_returning_monthly"]
    new_in_period = sum(1 for c in cust if c["first_order_date"].startswith("2025-0"))
    returning = k["total_customers"] - new_in_period
    repeat = sum(1 for c in cust if c["orders"] >= 2)
    p.banner("Khách hàng & Nhân viên — Ai mua nhiều, mua lại, ở đâu và ai bán giỏi")

    p.kpi(14, 72, 300, 70, "Khách hàng đã mua", f"{k['total_customers']}", C["navy"])
    p.kpi(322, 72, 300, 70, "Khách mới trong kỳ", f"{new_in_period}", C["teal"])
    p.kpi(630, 72, 300, 70, "Khách quay lại", f"{returning}", C["blue"])
    p.kpi(938, 72, 328, 70, "Tỷ lệ khách mua lại (≥ 2 đơn)", f"{100*repeat/k['total_customers']:.1f}%".replace(".", ","), C["amber"])

    # stacked: new vs returning by month
    p.card(14, 150, 620, 250, "Khách mới vs khách quay lại theo tháng")
    labels = [r["ym"] for r in nr]
    stacked_v(d, 24, 186, 600, 206, labels,
              [("Khách mới", [r["new_customers"] for r in nr], C["teal"]),
               ("Khách quay lại", [r["returning_customers"] for r in nr], C["blue"])])
    legend(d, 430, 158, [("Khách mới", C["teal"]), ("Khách quay lại", C["blue"])])

    # top customers table
    p.card(642, 150, 624, 250, "Khách hàng theo doanh thu")
    rows = [(c["customer"], c["city"], f"{c['orders']}", mn(c["revenue"]), mn(c["revenue"] / max(c["orders"], 1)))
            for c in cust]
    table(d, 654, 186, 600, 208, ["Khách hàng", "Thành phố", "Đơn", "Doanh thu", "TB/đơn"], rows,
          col_widths=[160, 150, 50, 120, 120], font_size=10, row_h=24)

    # bar city
    p.card(14, 408, 400, 300, "Doanh thu theo thành phố")
    cities = DATA["by_city"]
    bar_h(d, 26, 454, 376, 246, [c["city"] for c in cities], [c["revenue"] for c in cities],
          C["teal"], value_fmt=lambda v: mn(v))

    # donut by role
    p.card(422, 408, 330, 300, "Doanh thu theo vai trò nhân viên")
    emps = DATA["by_employee"]
    role_rev: dict = {}
    for e in emps:
        role_rev[e["role"]] = role_rev.get(e["role"], 0) + e["revenue"]
    roles = sorted(role_rev.items(), key=lambda x: -x[1])
    donut(d, 512, 568, 64, [r[1] for r in roles], [r[0] for r in roles],
          [C["series"][i] for i in range(len(roles))])

    # employee performance
    p.card(760, 408, 506, 300, "Hiệu suất nhân viên bán hàng")
    rows = [(e["employee"], e["role"], f"{e['orders']}", mn(e["revenue"]), mn(e["revenue"] / max(e["orders"], 1))) for e in emps]
    table(d, 770, 446, 486, 254, ["Nhân viên", "Vai trò", "Đơn", "Doanh thu", "TB/đơn"], rows,
          col_widths=[130, 140, 44, 86, 86], font_size=10, row_h=30)
    p.save("Page3_KhachHang.png")


# ---------------------------------------------------------------------------
# MODEL — STAR SCHEMA DIAGRAM (đối chiếu TMDL)
# ---------------------------------------------------------------------------
def render_model():
    Wm, Hm = 1280, 760
    img = Image.new("RGB", (Wm, Hm), C["bg"])
    d = ImageDraw.Draw(img)
    d.text((20, 14), "Mô hình dữ liệu Power BI — Star Schema (Bao_Cao.SemanticModel)", font=F(18, True), fill=C["navy"])
    d.text((20, 42), "5 quan hệ nhiều-1 (nhiều : 1), lọc một chiều từ bảng chiều → bảng sự kiện · Fact_Sales (47 dòng) · Fact_Inventory (15 dòng)",
           font=F(11), fill=C["muted"])

    boxes = {
        "Dim_Products": (470, 70, 250, 250, C["teal"], ["product_id PK", "category_id (ẩn)", "sku", "product_name", "unit_price", "stock_quantity", "reorder_level", "is_active", "category_name", "is_low_stock (ẩn)"]),
        "Dim_Customers": (470, 360, 250, 190, C["teal"], ["customer_id PK", "customer_name", "phone", "email", "city", "first_order_date (ẩn)"]),
        "Dim_Employees": (470, 590, 250, 150, C["teal"], ["employee_id PK", "employee_code", "employee_name", "role", "phone", "is_active"]),
        "Dim_Date": (850, 150, 250, 260, C["teal"], ["Date PK (yyyy-mm-dd)", "Year", "Quarter", "YearQuarter", "YearMonth", "YearMonthNo (ẩn, sort)", "MonthName", "MonthYear", "DayOfWeek"]),
        "Fact_Sales": (80, 300, 270, 300, C["blue"], ["order_id (ẩn)", "order_code", "order_day (FK Date)", "order_timestamp (ẩn)", "order_status", "customer_id FK (ẩn)", "employee_id FK (ẩn)", "product_id FK (ẩn)", "quantity", "unit_price", "revenue = qty × price", "completed_revenue (ẩn)"]),
        "Fact_Inventory": (80, 60, 270, 190, C["blue"], ["product_id FK (ẩn)", "stock_quantity", "reorder_level", "unit_price", "inventory_value", "is_low_stock", "is_active"]),
        "_Measures": (850, 480, 380, 150, C["amber"], ["39 measures DAX theo 5 thư mục:", "1. Doanh thu & Bán hàng", "2. Tăng trưởng (MoM, Running, YTD)", "3. Sản phẩm & Tồn kho", "4. Khách hàng & Nhân viên", "5. Phụ trợ UI"]),
    }

    def box(name):
        x, y, w, h, col, lines = boxes[name]
        d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=C["white"], outline=col, width=2)
        d.rectangle([x, y, x + w, y + 30], fill=col)
        d.text((x + 10, y + 15), name, font=F(13, True), fill=C["white"], anchor="lm")
        for i, ln in enumerate(lines):
            d.text((x + 10, y + 38 + i * 17), ln, font=F(10), fill=C["text"])
        return (x, y, w, h)

    for n in boxes:
        box(n)

    def rel(src, dst, label):
        sx, sy, sw, sh, *_ = boxes[src]
        dx, dy, dw, dh, *_ = boxes[dst]
        # nối cạnh gần nhau
        if src == "Fact_Sales" and dst.startswith("Dim_"):
            x1, y1 = sx + sw, sy + sh / 2
            x2, y2 = dx, dy + dh / 2
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2
        elif src == "Fact_Inventory" and dst == "Dim_Products":
            x1, y1 = sx + sw, sy + sh / 2
            x2, y2 = dx, dy + 40
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 10
        elif src == "Fact_Sales" and dst == "Dim_Date":
            x1, y1 = sx + sw, sy + 50
            x2, y2 = dx, dy + dh - 20
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 + 12
        else:
            x1, y1 = sx + sw, sy + sh / 2
            x2, y2 = dx, dy + dh / 2
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2
        d.line([x1, y1, x2, y2], fill=C["muted"], width=2)
        d.text((lx, ly), label, font=F(9, True), fill=C["navy"], anchor="mm",
               stroke_width=3, stroke_fill=C["bg"])
        # đầu "1" phía chiều, dấu "*" phía fact
        d.text((x2 + (8 if x2 > x1 else -8), y2 - 10), "1", font=F(11, True), fill=C["teal"], anchor="mm")
        d.text((x1 + (-10 if x2 > x1 else 10), y1 - 10), "*", font=F(14, True), fill=C["blue"], anchor="mm")

    rel("Fact_Sales", "Dim_Products", "product_id")
    rel("Fact_Sales", "Dim_Customers", "customer_id")
    rel("Fact_Sales", "Dim_Employees", "employee_id")
    rel("Fact_Sales", "Dim_Date", "order_day = Date")
    rel("Fact_Inventory", "Dim_Products", "product_id")

    d.text((80, 640), "Nguồn: 7 bảng 3NF trên Supabase (PostgreSQL) → Power Query PostgreSQL.Database(Server, Database)",
           font=F(11), fill=C["muted"])
    d.text((80, 662), "Tham số: Server = aws-0-<region>.pooler.supabase.com:5432 · Database = postgres · chế độ Import · Dim_Date đánh dấu Mark as date table",
           font=F(11), fill=C["muted"])
    d.text((80, 684), "Quan hệ tất cả là nhiều-1 (*:1), lọc một chiều (cross-filter Single), không quan hệ nhiều-nhiều, không bảng mồ côi.",
           font=F(11), fill=C["muted"])
    img.save(os.path.join(EV, "Model_StarSchema.png"), "PNG")
    print("  ✔ Model_StarSchema.png")


# ---------------------------------------------------------------------------
# DAX vs SQL reconciliation table
# ---------------------------------------------------------------------------
def render_reconciliation():
    k = DATA["kpi"][0]
    inv = DATA["kpi_inventory"][0]
    monthly = DATA["monthly"]
    revs = [m["revenue"] for m in monthly]
    mom_last = (revs[-1] - revs[-2]) / revs[-2]
    top5 = sum(t["revenue"] for t in DATA["top_products"][:5])
    rows_data = [
        ("Total Revenue", "SUM revenue, status = completed", "SELECT SUM(quantity*unit_price) ... WHERE status='completed'", vnd(k["total_revenue"])),
        ("Total Orders", "DISTINCTCOUNT order_id (completed)", "SELECT COUNT(DISTINCT order_id) ... completed", f"{k['total_orders']}"),
        ("Total Quantity", "SUM quantity (completed)", "SELECT SUM(quantity) ... completed", f"{k['total_quantity']}"),
        ("Avg Order Value", "Total Revenue / Total Orders", "19.210.000 / 21", vnd(k["total_revenue"] / k["total_orders"])),
        ("Total Customers", "DISTINCTCOUNT customer_id (completed)", "SELECT COUNT(DISTINCT customer_id) ...", f"{k['total_customers']}"),
        ("Products Sold", "DISTINCTCOUNT product_id (completed)", "SELECT COUNT(DISTINCT product_id) ...", f"{k['products_sold']}"),
        ("MoM Growth % (T6)", "so với T5: 1.880.000 / 3.340.000", "(1.880.000 - 3.340.000) / 3.340.000", f"{mom_last*100:+.1f}%".replace(".", ",")),
        ("Top 5 Concentration %", "Top 5 Products Revenue / Total Revenue", f"{top5:,} / {k['total_revenue']:,}".replace(",", "."), f"{100*top5/k['total_revenue']:.1f}%".replace(".", ",")),
        ("Total Inventory Value", "SUM(stock_quantity*unit_price), is_active", "SELECT SUM(stock_quantity*unit_price) ... is_active", vnd(inv["total_inventory_value"])),
        ("Low Stock Count", "SUM is_low_stock (active)", "stock_quantity <= reorder_level", f"{inv['low_stock_count']}"),
        ("Low Stock Value", "SUM inventory_value (low stock)", "3 SKU tồn thấp", vnd(inv["low_stock_value"])),
    ]
    Wt = 1280
    Ht = 60 + 28 + len(rows_data) * 30 + 50
    img = Image.new("RGB", (Wt, Ht), C["bg"])
    d = ImageDraw.Draw(img)
    d.text((20, 12), "Kiểm đối số liệu: Measure DAX (Power BI) ↔ Truy vấn SQL (Supabase)", font=F(18, True), fill=C["navy"])
    d.text((20, 40), "Nguồn: powerbi/evidence/data.json trích từ CSDL seed database/supabase_schema_and_seed.sql (24 đơn, 47 dòng hàng, 60 log tồn kho)",
           font=F(11), fill=C["muted"])
    table(d, 20, 66, Wt - 40, Ht - 100, ["Measure DAX", "Công thức / ngữ cảnh lọc", "Truy vấn SQL kiểm đối", "Kết quả kỳ vọng"],
          rows_data, col_widths=[220, 330, 450, 220], font_size=11, row_h=30)
    img.save(os.path.join(EV, "DAX_KiemDoi.png"), "PNG")
    print("  ✔ DAX_KiemDoi.png")


if __name__ == "__main__":
    print("▶ Vẽ ảnh evidence từ dữ liệu thật …")
    render_page1()
    render_page2()
    render_page3()
    render_model()
    render_reconciliation()
    print("✔ Xong →", EV)
