#!/usr/bin/env python3
"""
Sinh `powerbi/DAX_Library.md` — bảng tra cứu toàn bộ measure DAX của model
(trích trực tiếp từ `Bao_Cao.SemanticModel/definition/tables/_Measures.tmdl`
để tài liệu luôn khớp 100% với model).

Chạy:  python3 powerbi/tools/gen_dax_doc.py
"""
from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TMDL = os.path.join(ROOT, "Bao_Cao.SemanticModel", "definition", "tables", "_Measures.tmdl")
OUT = os.path.join(ROOT, "DAX_Library.md")


def parse_measures():
    text = open(TMDL, encoding="utf-8").read()
    items = []
    # Tách thành từng block measure: từ dòng "\tmeasure 'Name' =" tới trước đối tượng kế tiếp
    # ở cấp 1 (measure/column/partition) hoặc hết file.
    starts = list(re.finditer(r"^((?:\t///[^\n]*\n)*)\tmeasure '([^']+)' =", text, re.M))
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        # cắt sớm nếu gặp column/partition ở cấp 1 trước measure kế tiếp
        nxt = re.search(r"^\t(?:column|partition)\b", text[m.end():end], re.M)
        if nxt:
            end = m.end() + nxt.start()
        block = text[m.end():end]
        doc = "\n".join(l.strip()[4:] for l in m.group(1).strip().splitlines()) if m.group(1).strip() else ""
        name = m.group(2)
        # phần biểu thức: tới dòng thuộc tính đầu tiên (\t\t...) hoặc hết block
        prop_m = re.search(r"^\t\t(?:formatString|displayFolder|isHidden|lineageTag|changedProperty|annotation)\b",
                           block, re.M)
        expr_raw = block[:prop_m.start()] if prop_m else block
        props = block[prop_m.start():] if prop_m else ""
        expr = expr_raw.strip("\n")
        expr = "\n".join(l[3:] if l.startswith("\t\t\t") else l.strip() for l in expr.splitlines())
        fm = re.search(r"^\t\tformatString: ([^\n]+)", props, re.M)
        folder_m = re.search(r"^\t\tdisplayFolder: ([^\n]+)", props, re.M)
        fmt = fm.group(1).strip() if fm else "General"
        folder = (folder_m.group(1) if folder_m else "(khác)").strip()
        items.append({"name": name, "expr": expr, "fmt": fmt, "folder": folder, "doc": doc})
    return items


def main() -> int:
    items = parse_measures()
    folders: dict[str, list] = {}
    for it in items:
        folders.setdefault(it["folder"], []).append(it)

    folder_desc = {
        "1. Doanh thu & Bán hàng": "KPI trang 1 & 2",
        "2. Tăng trưởng": "Biểu đồ combo doanh thu/MoM trang 1",
        "3. Sản phẩm & Tồn kho": "Trang 2 — Top bán chạy, cảnh báo tồn",
        "4. Khách hàng & Nhân viên": "Trang 3 — khách mới/quay lại, hiệu suất",
        "5. Phụ trợ UI": "Card drill-through, tiêu đề động",
    }
    lines = [
        "# Thư viện DAX — Bao_Cao.SemanticModel",
        "",
        "> Sinh tự động từ `Bao_Cao.SemanticModel/definition/tables/_Measures.tmdl` bằng `tools/gen_dax_doc.py`.",
        "> Mọi measure đều lọc `'Fact_Sales'[order_status] = \"completed\"` trừ khi ghi chú khác (đơn pending/cancelled không tính doanh thu).",
        "",
        f"Tổng: **{len(items)} measure** trong {len(folders)} thư mục hiển thị.",
        "",
        "| Thư mục | Số measure | Dùng cho |",
        "|---|---|---|",
    ]
    for fname in sorted(folders):
        lines.append(f"| {fname} | {len(folders[fname])} | {folder_desc.get(fname, '')} |")
    lines.append("")
    for folder in sorted(folders):
        lines.append(f"## {folder}")
        lines.append("")
        for it in folders[folder]:
            lines.append(f"### {it['name']}")
            if it["doc"]:
                lines.append("")
                lines.append(it["doc"])
            lines.append("")
            lines.append("```dax")
            lines.append(it["expr"])
            lines.append("```")
            lines.append("")
            lines.append("- Format: `General` (measure văn bản — TMDL không có dòng formatString)"
                         if it["fmt"] == "General" else f"- Format: `{it['fmt']}`")
            lines.append("")

    lines += [
        "## Quy ước đặt tên & kiểm đối số liệu",
        "",
        "- Tên measure tiếng Anh không dấu (an toàn khi gọi trong DAX, Q&A và URL API); mô tả tiếng Việt trong `///` (hiển thị trong Data pane và tooltip).",
        "- `Total Revenue` = `SUM(Fact_Sales[revenue])` với `order_status = \"completed\"` → khớp truy vấn kiểm đối SQL:",
        "",
        "```sql",
        "SELECT SUM(oi.quantity * oi.unit_price) AS total_revenue",
        "FROM order_items oi JOIN orders o USING (order_id)",
        "WHERE o.status = 'completed';   -- 19.210.000 ₫",
        "```",
        "",
        "- Các con số kỳ vọng trên dữ liệu mẫu (24 đơn, 47 dòng hàng) xem `evidence/DAX_KiemDoi.png` và `evidence/data.json`.",
        "",
    ]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"✔ DAX_Library.md: {len(items)} measures → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
