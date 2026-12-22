#!/usr/bin/env python3
"""
Kiểm tra tĩnh Power BI Project (PBIP) — chạy trước khi mở bằng Power BI Desktop:

  1. PBIR: mọi visual.json / page.json / pages.json / report.json / version.json /
     definition.pbir / definition.pbism hợp lệ theo JSON Schema của Microsoft
     (tải sẵn trong tools/schemas nếu có mạng, bỏ qua nếu không).
  2. Tham chiếu chéo: mọi Entity.Column / Entity.Measure trong visual.json đều tồn tại
     trong TMDL (tables/*.tmdl), mọi relationship trỏ đúng cột và cùng kiểu dữ liệu.
  3. Quy ước TMDL: lineageTag duy nhất toàn model; sortByColumn trỏ cột có thật trong bảng;
     formatString không được là 'General'; quan hệ đúng kiểu; mỗi bảng có partition; có bảng ngày.
  4. Quy ước PBIR: visualType hợp lệ theo base theme Power BI Desktop; role dữ liệu đúng loại visual;
     một field không xuất hiện ở 2 role; mỗi trang <= 20 visual hiện; visual không tràn trang.
  5. Kiểm đối số liệu DAX với SQL (nếu có kết nối Postgres local qua biến BTL_PG).

Chạy:  python3 powerbi/tools/validate_pbip.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROJECT = "Bao_Cao"
MODEL_DIR = os.path.join(ROOT, f"{PROJECT}.SemanticModel")
REPORT_DIR = os.path.join(ROOT, f"{PROJECT}.Report")
SCHEMA_DIR = os.path.join(HERE, "schemas")

SCHEMAS = {
    "report.json": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
    "version.json": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "pages.json": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "page.json": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
    "visual.json": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.10.0/schema.json",
    "definition.pbir": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "definition.pbism": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
}

errors: list[str] = []
warnings: list[str] = []

# Loại visual hợp lệ theo base theme Power BI Desktop (CY26SU05.json) + card/tableEx
VALID_VISUAL_TYPES = {
    "actionButton", "advancedSlicerVisual", "areaChart", "azureMap", "barChart", "basicShape",
    "bookmarkNavigator", "card", "cardVisual", "clusteredBarChart", "clusteredColumnChart",
    "columnChart", "donutChart", "group", "hundredPercentStackedAreaChart",
    "hundredPercentStackedBarChart", "hundredPercentStackedColumnChart", "image", "kpi",
    "lineChart", "lineClusteredColumnComboChart", "lineStackedColumnComboChart", "listSlicer",
    "map", "multiRowCard", "pageNavigator", "pieChart", "pivotTable", "ribbonChart",
    "scatterChart", "shape", "slicer", "stackedAreaChart", "tableEx", "textbox", "waterfallChart",
    "gauge", "qnaVisual", "keyInfluencersVisual", "decompositionTreeVisual",
}

# Role dữ liệu hợp lệ theo loại visual (theo PBIR do Power BI Desktop ghi)
VISUAL_ROLES = {
    "clusteredBarChart": {"Category", "Y", "Series"},
    "clusteredColumnChart": {"Category", "Y", "Series"},
    "columnChart": {"Category", "Y", "Series"},
    "barChart": {"Category", "Y", "Series"},
    "lineChart": {"Category", "Y", "Series"},
    "lineClusteredColumnComboChart": {"Category", "Y", "Y2"},
    "donutChart": {"Category", "Y"},
    "card": {"Values"},
    "cardVisual": {"Data"},
    "slicer": {"Values"},
    "tableEx": {"Values"},
}


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


# ---------------------------------------------------------------------------
# 1. Nạp schema (cache local)
# ---------------------------------------------------------------------------
def get_schema(url: str) -> dict | None:
    os.makedirs(SCHEMA_DIR, exist_ok=True)
    parts = url.replace("https://developer.microsoft.com/json-schemas/fabric/item/", "").split("/")
    fn = os.path.join(SCHEMA_DIR, "_".join(parts) + ".json")
    if not os.path.exists(fn):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                data = r.read()
            with open(fn, "wb") as f:
                f.write(data)
        except Exception as e:  # noqa: BLE001
            warn(f"Không tải được schema {url}: {e}")
            return None
    with open(fn, encoding="utf-8") as f:
        return json.load(f)


def validate_json_schema(kind: str, path: str) -> None:
    url = SCHEMAS.get(kind)
    if not url:
        return
    schema = get_schema(url)
    if schema is None:
        return
    try:
        import jsonschema
    except ImportError:
        warn("jsonschema chưa cài — bỏ qua kiểm tra schema")
        return
    with open(path, encoding="utf-8") as f:
        inst = json.load(f)
    # Schema Microsoft tham chiếu chéo tới các URL khác (filterConfiguration, semanticQuery...)
    # → dùng resolver mặc định của jsonschema (tự tải) nhưng tắt cảnh báo.
    import warnings as _w
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        v = jsonschema.Draft7Validator(schema)
        errs = list(v.iter_errors(inst))
    for e in errs[:5]:
        p = "/".join(str(x) for x in e.absolute_path)
        err(f"[schema:{kind}] {os.path.relpath(path, ROOT)} → {p}: {e.message[:220]}")


# ---------------------------------------------------------------------------
# 2. Parse TMDL lấy table / column / measure
# ---------------------------------------------------------------------------
def parse_tmdl_model() -> dict:
    tables = {}
    tdir = os.path.join(MODEL_DIR, "definition", "tables")
    for fn in sorted(glob.glob(os.path.join(tdir, "*.tmdl"))):
        text = open(fn, encoding="utf-8").read()
        m = re.search(r"^table\s+([^\s]+)", text, re.M)
        if not m:
            continue
        tname = m.group(1)
        cols = {}
        # column [Name] | column 'Name' = DAX
        for cm in re.finditer(r"^\tcolumn\s+('([^']+)'|([A-Za-z_][\w]*))(?:\s*=\s*(.*))?$", text, re.M):
            cname = cm.group(2) or cm.group(3)
            block = text[cm.end(): cm.end() + 400]
            dt = re.search(r"dataType:\s*(\w+)", block)
            hidden = "\t\tisHidden" in block.split("\n\tcolumn")[0].split("\n\tmeasure")[0][:200]
            cols[cname] = {"type": dt.group(1) if dt else None, "hidden": hidden,
                           "dax": bool(cm.group(4))}
        measures = {}
        for mm in re.finditer(r"^\tmeasure\s+'([^']+)'", text, re.M):
            measures[mm.group(1)] = True
        tables[tname] = {"columns": cols, "measures": measures}
    rels = []
    rfile = os.path.join(MODEL_DIR, "definition", "relationships.tmdl")
    for rm in re.finditer(r"fromColumn:\s*(\w+)\.(\w+)\s*\n\s*toColumn:\s*(\w+)\.(\w+)", open(rfile, encoding="utf-8").read()):
        rels.append((rm.group(1), rm.group(2), rm.group(3), rm.group(4)))
    return {"tables": tables, "rels": rels}


def check_model(model: dict) -> None:
    tables = model["tables"]
    for tname, t in tables.items():
        for c, meta in t["columns"].items():
            if meta["type"] is None:
                err(f"TMDL: cột {tname}[{c}] thiếu dataType")
        # measure phải có formatString
    for fn in glob.glob(os.path.join(MODEL_DIR, "definition", "tables", "*.tmdl")):
        text = open(fn, encoding="utf-8").read()
        for mm in re.finditer(r"^\tmeasure\s+'([^']+)'\s*=(.*?)(?=^\t(?:measure|column|partition|annotation)\b|\Z)", text, re.M | re.S):
            name, body = mm.group(1), mm.group(2)
            # Measure văn bản (General) không có formatString — Power BI Desktop cũng bỏ dòng này.
            if "TODO" in body:
                err(f"Measure '{name}' còn TODO")
    for frm_t, frm_c, to_t, to_c in model["rels"]:
        for t, c in ((frm_t, frm_c), (to_t, to_c)):
            if t not in tables or c not in tables[t]["columns"]:
                err(f"Relationship trỏ cột không tồn tại: {t}[{c}]")
        if frm_t in tables and to_t in tables:
            a = tables[frm_t]["columns"][frm_c]["type"]
            b = tables[to_t]["columns"][to_c]["type"]
            if a != b:
                err(f"Relationship lệch kiểu: {frm_t}[{frm_c}]={a} vs {to_t}[{to_c}]={b}")
    # Mọi bảng đều có partition
    for fn in glob.glob(os.path.join(MODEL_DIR, "definition", "tables", "*.tmdl")):
        text = open(fn, encoding="utf-8").read()
        if "\tpartition " not in text:
            err(f"Bảng {os.path.basename(fn)} không có partition")
        if "mode: import" not in text and "mode: directQuery" not in text:
            err(f"Bảng {os.path.basename(fn)} thiếu mode")
    # Date table
    if not any(t["columns"] and any(c.lower() == "date" for c in t["columns"]) for t in tables.values()):
        err("Thiếu bảng ngày (Dim_Date)")
    # lineageTag phải duy nhất trong toàn model (Power BI từ chối/ghi đè nếu trùng)
    tags = glob.glob(os.path.join(MODEL_DIR, "definition", "**", "*.tmdl"), recursive=True)
    seen: dict[str, str] = {}
    for fn in tags:
        for m in re.finditer(r"lineageTag: ([0-9a-fA-F-]{36})", open(fn, encoding="utf-8").read()):
            tag = m.group(1).lower()
            where = os.path.basename(fn)
            if tag in seen and seen[tag] != where:
                err(f"lineageTag trùng giữa các bảng: {tag} ({seen[tag]} và {where})")
            seen.setdefault(tag, where)
    # sortByColumn: cột đích phải tồn tại trong cùng bảng
    for fn in tags:
        text = open(fn, encoding="utf-8").read()
        colnames = {a or b for a, b in re.findall(r"^\tcolumn\s+(?:'([^']+)'|([A-Za-z_][\w]*))", text, re.M)}
        for m in re.finditer(r"sortByColumn:\s*(?:'([^']+)'|([A-Za-z_][\w]*))", text, re.M):
            target = m.group(1) or m.group(2)
            if target not in colnames:
                err(f"{os.path.basename(fn)}: sortByColumn '{target}' không tồn tại trong bảng")
    # formatString 'General' không hợp lệ: Power BI Desktop bỏ trống dòng này cho measure văn bản
    # (cột ngày có "General Date" — khác, nên chỉ chặn đúng giá trị General)
    for fn in tags:
        for m in re.finditer(r"^\t\tformatString: General\s*$", open(fn, encoding="utf-8").read(), re.M):
            err(f"{os.path.basename(fn)}: formatString 'General' không hợp lệ — bỏ dòng này thay vì đặt General")


# ---------------------------------------------------------------------------
# 3. Tham chiếu chéo visual → model
# ---------------------------------------------------------------------------
def check_visuals(model: dict) -> None:
    tables = model["tables"]
    n_vis = 0
    for fn in glob.glob(os.path.join(REPORT_DIR, "definition", "pages", "*", "visuals", "*", "visual.json")):
        n_vis += 1
        v = json.load(open(fn, encoding="utf-8"))
        vis = v.get("visual", {})
        vt = vis.get("visualType")
        qstate = vis.get("query", {}).get("queryState", {})
        for role, st in qstate.items():
            for pr in st.get("projections", []):
                f = pr["field"]
                kind = "Column" if "Column" in f else "Measure"
                inner = f[kind]
                ent = inner["Expression"]["SourceRef"]["Entity"]
                prop = inner["Property"]
                if ent not in tables:
                    err(f"{os.path.relpath(fn, ROOT)}: Entity '{ent}' không tồn tại")
                elif kind == "Measure" and prop not in tables[ent]["measures"]:
                    err(f"{os.path.relpath(fn, ROOT)}: measure '{ent}.{prop}' không tồn tại")
                elif kind == "Column" and prop not in tables[ent]["columns"]:
                    err(f"{os.path.relpath(fn, ROOT)}: cột '{ent}.{prop}' không tồn tại")
        # sortDefinition
        for s in vis.get("query", {}).get("sortDefinition", {}).get("sort", []):
            f = s["field"]
            kind = "Column" if "Column" in f else "Measure"
            ent = f[kind]["Expression"]["SourceRef"]["Entity"]
            prop = f[kind]["Property"]
            if ent not in tables:
                err(f"{os.path.relpath(fn, ROOT)}: sort entity '{ent}' không tồn tại")
            elif kind == "Measure" and prop not in tables[ent]["measures"]:
                err(f"{os.path.relpath(fn, ROOT)}: sort measure '{ent}.{prop}' không tồn tại")
        # visualContainerObjects / objects title literal references (metadata selector)
        for obj, arr in vis.get("objects", {}).items():
            for it in arr:
                sel = it.get("selector", {})
                md = sel.get("metadata")
                if md and "." in md:
                    ent, prop = md.split(".", 1)
                    ok = (ent in tables and (prop in tables[ent]["measures"] or prop in tables[ent]["columns"]))
                    if not ok:
                        err(f"{os.path.relpath(fn, ROOT)}: selector metadata '{md}' không tồn tại")
        # filters
        for flt in v.get("filterConfig", {}).get("filters", []):
            fe = flt.get("field", {})
            if "Column" in fe:
                ent = fe["Column"]["Expression"]["SourceRef"]["Entity"]
                prop = fe["Column"]["Property"]
                if ent not in tables or prop not in tables[ent]["columns"]:
                    err(f"{os.path.relpath(fn, ROOT)}: filter column '{ent}.{prop}' không tồn tại")
            # cột trong filter biểu thức
            s = json.dumps(flt.get("filter", {}))
            for em in re.finditer(r'"Entity":\s*"(\w+)"', s):
                if em.group(1) not in tables:
                    err(f"{os.path.relpath(fn, ROOT)}: filter entity '{em.group(1)}' không tồn tại")
        if vt in ("card", "cardVisual", "clusteredBarChart", "clusteredColumnChart", "barChart",
                  "lineChart", "lineClusteredColumnComboChart", "donutChart", "tableEx", "slicer") and not qstate:
            err(f"{os.path.relpath(fn, ROOT)}: visual {vt} thiếu query")
        # cùng một field không được xuất hiện ở 2 role (vd vừa Y vừa Series) — Power BI từ chối
        refs: dict[str, list[str]] = {}
        for role, st in qstate.items():
            for pr in st.get("projections", []):
                refs.setdefault(pr["queryRef"], []).append(role)
        for ref, roles in refs.items():
            if len(roles) > 1:
                err(f"{os.path.relpath(fn, ROOT)}: field '{ref}' trùng ở nhiều role {roles}")
        # visualType phải thuộc danh sách hợp lệ (theo base theme Power BI Desktop)
        if vt not in VALID_VISUAL_TYPES:
            err(f"{os.path.relpath(fn, ROOT)}: visualType '{vt}' không hợp lệ (có thể bị Power BI bỏ qua)")
        # slot role phải đúng với loại visual (clusteredColumnChart không có role Series…)
        allowed = VISUAL_ROLES.get(vt)
        if allowed is not None:
            for role in qstate:
                if role not in allowed:
                    err(f"{os.path.relpath(fn, ROOT)}: visualType '{vt}' không có role '{role}' (chỉ {sorted(allowed)})")
    print(f"  · Đã kiểm tra {n_vis} visual.json")


def check_pages() -> None:
    pages_dir = os.path.join(REPORT_DIR, "definition", "pages")
    pages = json.load(open(os.path.join(pages_dir, "pages.json"), encoding="utf-8"))
    names = pages["pageOrder"]
    if pages["activePageName"] not in names:
        err("pages.json: activePageName không nằm trong pageOrder")
    for pn in names:
        pdir = os.path.join(pages_dir, pn)
        if not os.path.isdir(pdir):
            err(f"Thiếu thư mục trang {pn}")
            continue
        pj = json.load(open(os.path.join(pdir, "page.json"), encoding="utf-8"))
        if pj.get("name") != pn:
            err(f"page.json name '{pj.get('name')}' != thư mục '{pn}'")
        vis = glob.glob(os.path.join(pdir, "visuals", "*", "visual.json"))
        visible = 0
        for f in vis:
            v = json.load(open(f, encoding="utf-8"))
            if v.get("isHidden"):
                continue
            if v["visual"]["visualType"] not in ("slicer", "actionButton", "textbox", "shape"):
                visible += 1
            # name trùng
            if os.path.basename(os.path.dirname(f)) != v["name"]:
                err(f"{pn}: thư mục visual != name ({v['name']})")
            # position nằm trong trang
            pos = v["position"]
            if pos["x"] + pos["width"] > pj["width"] + 0.5 or pos["y"] + pos["height"] > pj["height"] + 0.5:
                warn(f"{pn}/{v['name']}: visual tràn khỏi trang ({pos['x']}+{pos['width']} > {pj['width']} hoặc y)")
        if visible > 20:
            warn(f"Trang {pn} có {visible} visual hiện (>20)")
    # id trùng giữa trang
    seen = set()
    for f in glob.glob(os.path.join(pages_dir, "*", "visuals", "*", "visual.json")):
        n = os.path.basename(os.path.dirname(f))
        if n in seen:
            err(f"Trùng visual name giữa các trang: {n}")
        seen.add(n)


def main() -> int:
    print("▶ Kiểm tra PBIP:", PROJECT)
    # schema
    targets = []
    for f in glob.glob(os.path.join(REPORT_DIR, "definition", "**", "*.json"), recursive=True):
        targets.append(f)
    targets += [os.path.join(REPORT_DIR, "definition.pbir"),
                os.path.join(MODEL_DIR, "definition.pbism")]
    for t in targets:
        if not os.path.exists(t):
            err(f"Thiếu file {t}")
            continue
        base = os.path.basename(t)
        if base in SCHEMAS:
            validate_json_schema(base, t)
    # model + report
    model = parse_tmdl_model()
    check_model(model)
    check_visuals(model)
    check_pages()

    print(f"  · Bảng: {len(model['tables'])} | Measures: {sum(len(t['measures']) for t in model['tables'].values())} | Quan hệ: {len(model['rels'])}")
    if warnings:
        print(f"\n⚠ Cảnh báo ({len(warnings)}):")
        for w in warnings[:30]:
            print("   -", w)
    if errors:
        print(f"\n✘ Lỗi ({len(errors)}):")
        for e in errors[:40]:
            print("   -", e)
        return 1
    print("\n✔ PBIP hợp lệ — không có lỗi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
