"""Helper nhỏ sinh JSON PBIR (Power BI Enhanced Report Format) — dùng bởi gen_report.py."""
from __future__ import annotations

import hashlib
import json
import os

SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.10.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"

# Bảng màu chung (khớp MIS_Store_Theme.json)
C = {
    "navy": "#123A63",
    "blue": "#1F5FA8",
    "teal": "#1B8A9A",
    "amber": "#E08A2E",
    "red": "#C0392B",
    "green": "#2E7D32",
    "text": "#1B2A3A",
    "muted": "#5B6B7C",
    "border": "#D9E1EC",
    "bg": "#F4F6FA",
    "white": "#FFFFFF",
    "card_bg": "#FFFFFF",
}


# ---------------------------------------------------------------------------
# Biểu thức (expr) — literal
# ---------------------------------------------------------------------------
def lit(value: str) -> dict:
    """Literal Value: chuỗi hiển thị như Power BI ghi trong PBIR."""
    return {"expr": {"Literal": {"Value": value}}}


def lit_str(s: str) -> dict:
    """Chuỗi literal dạng DAX: 'abc' (escape nháy đơn)."""
    return lit("'" + s.replace("'", "''") + "'")


def raw_lit(value: str) -> dict:
    """Literal trần (không bọc expr) — dùng trong filter/Values của filterConfig."""
    return {"Literal": {"Value": value}}


def raw_str(s: str) -> dict:
    return raw_lit("'" + s.replace("'", "''") + "'")


def lit_num(n, kind="D") -> dict:
    """Số literal: D = double, L = int64."""
    return lit(f"{n}{kind}")


def lit_bool(b: bool) -> dict:
    return lit("true" if b else "false")


def solid(hex_color: str) -> dict:
    return {"solid": {"color": lit_str(hex_color)}}


# ---------------------------------------------------------------------------
# Field / projection
# ---------------------------------------------------------------------------
def col(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(prop: str, entity: str = "_Measures") -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field: dict, active=False, display_name=None) -> dict:
    """Tạo projection từ field (Column/Measure)."""
    kind = "Column" if "Column" in field else "Measure"
    inner = field[kind]
    prop = inner["Property"]
    entity = inner["Expression"]["SourceRef"]["Entity"]
    p = {
        "field": field,
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }
    if active:
        p["active"] = True
    if display_name:
        p["displayName"] = display_name
    return p


def qs(**roles) -> dict:
    """queryState: qs(Category=[proj(...)], Y=[proj(...)])."""
    return {role: {"projections": projs} for role, projs in roles.items() if projs}


def sort_by(field: dict, direction: str = "Descending", default: bool = False) -> dict:
    return {
        "sort": [{"field": field, "direction": direction}],
        "isDefaultSort": default,
    }


# ---------------------------------------------------------------------------
# Formatting objects
# ---------------------------------------------------------------------------
def title_obj(text: str, color=None, size=11, family="Segoe UI Semibold", align="left", show=True) -> dict:
    return {
        "title": [{
            "properties": {
                "show": lit_bool(show),
                "text": lit_str(text),
                "fontFamily": lit_str(family),
                "fontSize": lit_num(size),
                "fontColor": solid(color or C["navy"]),
                "alignment": lit_str(align),
                "bold": lit_bool(True),
            }
        }]
    }


def container_objects(title=None, color=None, size=11, background=None, border=True,
                      padding=10, show_header=False, align="left"):
    """visualContainerObjects dùng chung cho hầu hết visual."""
    vco: dict = {}
    bg = background if background is not None else C["card_bg"]
    vco["background"] = [{"properties": {
        "show": lit_bool(True), "color": solid(bg), "transparency": lit_num(0),
    }}]
    vco["border"] = [{"properties": {
        "show": lit_bool(border), "color": solid(C["border"]),
        "radius": lit_num(8), "width": lit_num(1),
    }}]
    vco["dropShadow"] = [{"properties": {"show": lit_bool(False)}}]
    vco["visualHeader"] = [{"properties": {"show": lit_bool(show_header)}}]
    if padding is not None:
        vco["padding"] = [{"properties": {
            "top": lit_num(padding), "bottom": lit_num(padding),
            "left": lit_num(padding), "right": lit_num(padding),
        }}]
    if title is not None:
        vco.update(title_obj(title, color=color, size=size, align=align))
    return vco


def axis_style(show=True, color=None, size=9, grid=True):
    return [{"properties": {
        "show": lit_bool(show),
        "fontFamily": lit_str("Segoe UI"),
        "fontSize": lit_num(size),
        "labelColor": solid(color or C["muted"]),
        "gridlineShow": lit_bool(grid),
        "gridlineColor": solid("#E8EDF4"),
        "showAxisTitle": lit_bool(False),
    }}]


def labels_style(show=True, color=None, size=9, family="Segoe UI Semibold", position=None, units=None, precision=None):
    props = {
        "show": lit_bool(show),
        "color": solid(color or C["navy"]),
        "fontFamily": lit_str(family),
        "fontSize": lit_num(size),
    }
    if position:
        props["labelPosition"] = lit_str(position)
    if units is not None:
        props["labelDisplayUnits"] = lit_num(units)
    if precision is not None:
        # Power BI Desktop ghi labelPrecision dạng số nguyên ("0L", "1L"), labelDisplayUnits dạng "1000000D"
        props["labelPrecision"] = lit_num(precision, "L")
    return [{"properties": props}]


def legend_style(show=False, position="Top", size=9):
    return [{"properties": {
        "show": lit_bool(show),
        "position": lit_str(position),
        "fontFamily": lit_str("Segoe UI"),
        "fontSize": lit_num(size),
        "labelColor": solid(C["muted"]),
    }}]


def data_point_color(hex_color: str, by_category: bool = True) -> dict:
    """Màu cột/điểm dữ liệu — selector wildcard để áp cho mọi điểm."""
    sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]} if by_category else None
    item = {"properties": {"fill": solid(hex_color), "borderShow": lit_bool(False)}}
    if sel:
        item["selector"] = sel
    return item


# ---------------------------------------------------------------------------
# Visual container
# ---------------------------------------------------------------------------
class Canvas:
    """Sinh visual.json liên tiếp cho 1 trang, tự tăng z / tabOrder."""

    def __init__(self):
        self.items = []
        self.z = 0
        self.tab = 0

    def add(self, name: str, x, y, w, h, visual: dict, filters=None, is_hidden=False):
        self.z += 1000
        self.tab += 1
        item = {
            "$schema": SCHEMA_VISUAL,
            "name": name,
            "position": {"x": x, "y": y, "z": self.z, "width": w, "height": h, "tabOrder": self.tab * 100},
            "visual": visual,
        }
        if filters:
            item["filterConfig"] = {"filters": filters}
        if is_hidden:
            item["isHidden"] = True
        self.items.append(item)
        return item


# ---------------------------------------------------------------------------
# Visual builders
# ---------------------------------------------------------------------------
def textbox(paragraphs, color=None, background=None, border=False, padding=0):
    """paragraphs: list of list[textRun] — mỗi phần tử ngoài là 1 paragraph."""
    paras = []
    for runs in paragraphs:
        paras.append({"textRuns": runs})
    visual = {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paras}}]},
        "visualContainerObjects": {
            "background": [{"properties": {"show": lit_bool(background is not None),
                                           "color": solid(background or C["white"]),
                                           "transparency": lit_num(0)}}],
            "border": [{"properties": {"show": lit_bool(border)}}],
            "padding": [{"properties": {
                "top": lit_num(padding), "bottom": lit_num(padding),
                "left": lit_num(padding), "right": lit_num(padding)}}],
        },
    }
    return visual


def run(text, size=10, color=None, bold=False, family="Segoe UI"):
    style = {"fontFamily": family, "fontSize": f"{size}pt", "color": color or C["text"]}
    if bold:
        style["fontWeight"] = "bold"
    return {"value": text, "textStyle": style}


def card(measure: str, display_name: str, color=None, size=20, title=None, text_size=None):
    """Card KPI (classic card) hiển thị 1 measure."""
    objects = {
        "labels": [{"properties": {
            "color": solid(color or C["navy"]),
            "fontSize": lit_num(size),
            "fontFamily": lit_str("Segoe UI Semibold"),
        }}],
        "categoryLabels": [{"properties": {
            "show": lit_bool(True),
            "color": solid(C["muted"]),
            "fontSize": lit_num(text_size or 10),
            "fontFamily": lit_str("Segoe UI"),
        }}],
    }
    vco = container_objects(title=None)
    vco["title"] = [{"properties": {"show": lit_bool(False)}}]
    return {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(meas(measure), display_name=display_name)]}}},
        "objects": objects,
        "visualContainerObjects": vco,
        "drillFilterOtherVisuals": True,
    }


def slicer(entity: str, prop: str, header: str, mode="Dropdown", multi=True):
    vco = container_objects(title=None, padding=8)
    vco["title"] = [{"properties": {"show": lit_bool(False)}}]
    return {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(col(entity, prop), active=True)]}}},
        "objects": {
            "data": [{"properties": {"mode": lit_str(mode)}}],
            "header": [{"properties": {
                "show": lit_bool(True), "text": lit_str(header),
                "fontFamily": lit_str("Segoe UI Semibold"), "textSize": lit_num(10),
                "fontColor": solid(C["navy"]),
            }}],
            "items": [{"properties": {
                "fontFamily": lit_str("Segoe UI"), "textSize": lit_num(10),
                "fontColor": solid(C["text"]),
            }}],
            # thuộc tính hợp lệ của slicer (theo file PBIR do Power BI Desktop ghi):
            # singleSelect / strictSingleSelect / selectAllCheckboxEnabled
            "selection": [{"properties": {
                "singleSelect": lit_bool(not multi),
                "strictSingleSelect": lit_bool(False),
                "selectAllCheckboxEnabled": lit_bool(True),
            }}],
        },
        "visualContainerObjects": vco,
    }


def bar_chart(kind: str, category, y_measure: str, title: str, color=None,
              sort_dir="Descending", labels=True, legend=False, series=None,
              label_units=None, label_precision=0, label_position="OutsideEnd"):
    """clusteredBarChart (ngang) / clusteredColumnChart (dọc) / columnChart (xếp chồng) / barChart.

    `label_position=None` sẽ bỏ thuộc tính (biểu đồ cột xếp chồng chỉ nhận InsideEnd/InsideBase/Auto).
    """
    state = {
        "Category": {"projections": [proj(category, active=True)]},
        "Y": {"projections": [proj(meas(y_measure))]},
    }
    if series is not None:
        state["Series"] = {"projections": [proj(series)]}
    sort_field = meas(y_measure) if sort_dir else category
    vertical = kind in ("clusteredColumnChart", "columnChart")
    objects = {
        "categoryAxis": axis_style(show=True, grid=False),
        "valueAxis": axis_style(show=vertical, grid=vertical),
        "legend": legend_style(show=legend),
        "labels": labels_style(show=labels, position=label_position, units=label_units, precision=label_precision),
    }
    dpo = data_point_color(color or C["blue"])
    objects["dataPoint"] = [dpo]
    q = {"queryState": state}
    if sort_dir:
        q["sortDefinition"] = sort_by(sort_field, sort_dir)
    return {
        "visualType": kind,
        "query": q,
        "objects": objects,
        "visualContainerObjects": container_objects(title=title),
        "drillFilterOtherVisuals": True,
    }


def line_chart(category, y_measure: str, title: str, color=None, sort_dir="Ascending",
               labels=True, units=None, precision=0):
    return {
        "visualType": "lineChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(category, active=True)]},
                "Y": {"projections": [proj(meas(y_measure))]},
            },
            "sortDefinition": sort_by(category, sort_dir),
        },
        "objects": {
            "categoryAxis": axis_style(show=True, grid=False),
            "valueAxis": axis_style(show=True, grid=True),
            "legend": legend_style(show=False),
            "labels": labels_style(show=labels, units=units, precision=precision),
            "dataPoint": [data_point_color(color or C["blue"])],
        },
        "visualContainerObjects": container_objects(title=title),
        "drillFilterOtherVisuals": True,
    }


def combo_chart(category, y_measure: str, y2_measure: str, title: str,
                bar_color=None, line_color=None, sort_dir="Ascending"):
    """Cột doanh thu theo tháng + đường tăng trưởng MoM (trục phụ)."""
    return {
        "visualType": "lineClusteredColumnComboChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(category, active=True)]},
                "Y": {"projections": [proj(meas(y_measure))]},
                "Y2": {"projections": [proj(meas(y2_measure))]},
            },
            "sortDefinition": sort_by(category, sort_dir),
        },
        "objects": {
            "categoryAxis": axis_style(show=True, grid=False),
            "valueAxis": axis_style(show=True, grid=True),
            "legend": legend_style(show=True, position="Top"),
            "labels": labels_style(show=False),
            "lineStyles": [{"properties": {"strokeWidth": lit_num(2)}}],
            "dataPoint": [
                {"properties": {"fill": solid(bar_color or C["blue"])},
                 "selector": {"metadata": f"_Measures.{y_measure}"}},
                {"properties": {"fill": solid(line_color or C["amber"])},
                 "selector": {"metadata": f"_Measures.{y2_measure}"}},
            ],
        },
        "visualContainerObjects": container_objects(title=title),
        "drillFilterOtherVisuals": True,
    }


def donut_chart(category, y_measure: str, title: str, sort_dir="Descending", label_style="Category, percent of total"):
    return {
        "visualType": "donutChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(category, active=True)]},
                "Y": {"projections": [proj(meas(y_measure))]},
            },
            "sortDefinition": sort_by(meas(y_measure), sort_dir),
        },
        "objects": {
            "legend": legend_style(show=True, position="RightCenter"),
            "labels": [{"properties": {
                "show": lit_bool(True),
                "labelStyle": lit_str(label_style),
                "fontSize": lit_num(9),
                "color": solid(C["text"]),
            }}],
        },
        "visualContainerObjects": container_objects(title=title),
        "drillFilterOtherVisuals": True,
    }


def table_visual(columns, title: str, column_widths=None, sort=None):
    """tableEx — columns: list of field dict (Column/Measure)."""
    projections = []
    for f in columns:
        if isinstance(f, tuple) and f[0] == "m":
            projections.append(proj(meas(f[1]), display_name=f[2] if len(f) > 2 else None))
        elif isinstance(f, tuple) and f[0] == "c":
            projections.append(proj(col(f[1], f[2]), display_name=f[3] if len(f) > 3 else None))
        else:
            projections.append(proj(f))
    q = {"queryState": {"Values": {"projections": projections}}}
    if sort:
        q["sortDefinition"] = sort_by(sort[0], sort[1])
    objects = {}
    if column_widths:
        objects["columnWidth"] = [
            {"properties": {"value": lit_num(w)}, "selector": {"metadata": ref}}
            for ref, w in column_widths.items()
        ]
    return {
        "visualType": "tableEx",
        "query": q,
        "objects": objects,
        "visualContainerObjects": container_objects(title=title),
        "drillFilterOtherVisuals": True,
    }


def back_button():
    return {
        "visualType": "actionButton",
        "objects": {
            "icon": [{"properties": {
                "shapeType": lit_str("back"),
                "lineColor": solid(C["white"]),
                "lineWeight": lit_num(2),
            }, "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
            "fill": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        },
        "visualContainerObjects": {
            "visualLink": [{"properties": {"show": lit_bool(True), "type": lit_str("Back")}}],
            "background": [{"properties": {"show": lit_bool(False)}}],
            "border": [{"properties": {"show": lit_bool(False)}}],
        },
    }


# ---------------------------------------------------------------------------
# Filter builders (filterConfig.filters)
# ---------------------------------------------------------------------------
def filter_categorical(entity: str, prop: str, values: list, lit_type="str") -> dict:
    """Bộ lọc categorical (In) trên 1 cột."""
    lit_vals = []
    for v in values:
        if lit_type == "str":
            lit_vals.append(raw_str(v))
        elif lit_type == "int":
            lit_vals.append(raw_lit(f"{v}L"))
        else:
            lit_vals.append(raw_lit(f"{v}D"))
    # tên filter phải tất định giữa các lần chạy (hash() của Python bị random hóa theo process)
    digest = hashlib.md5(f"{entity}|{prop}|{lit_type}|{values}".encode()).hexdigest()[:8]
    return {
        "name": f"filter_{entity}_{prop}_{digest}",
        "field": col(entity, prop),
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "f", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": prop}}],
                "Values": [lit_vals],
            }}}],
        },
    }


def filter_topn(entity: str, prop: str, by_entity: str, by_column: str, top_n: int = 10,
                direction: int = 2) -> dict:
    """Bộ lọc TopN theo tổng 1 cột (SUM) của bảng sự kiện."""
    return {
        "name": f"filter_topn_{entity}_{prop}_{top_n}",
        "field": col(entity, prop),
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                    "Version": 2,
                    "From": [
                        {"Name": "p", "Entity": entity, "Type": 0},
                        {"Name": "s", "Entity": by_entity, "Type": 0},
                    ],
                    "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": prop}, "Name": "field"}],
                    "OrderBy": [{"Direction": direction, "Expression": {"Aggregation": {
                        "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": by_column}},
                        "Function": 0,
                    }}}],
                    "Top": top_n,
                }}}, "Type": 2},
                {"Name": "p", "Entity": entity, "Type": 0},
            ],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": prop}}],
                "Table": {"SourceRef": {"Source": "subquery"}},
            }}}],
        },
        "howCreated": "User",
    }


# ---------------------------------------------------------------------------
# Ghi file
# ---------------------------------------------------------------------------
def dump(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
